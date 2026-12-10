import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from datetime import datetime
from passlib.context import CryptContext
import db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-change-me")

password_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")





@app.route("/")
def index():
    pseudo = session.get("pseudo")
    est_mj = False

    if pseudo:
        with db.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT EXISTS(
                        SELECT 1 FROM Participe
                        WHERE Pseudo = %s AND Est_MJ = TRUE
                    );
                    """,
                    (pseudo,)
                )
                est_mj = cur.fetchone()[0]

    return render_template("index.html", pseudo=pseudo, est_mj=est_mj)









@app.route("/inscription", methods=["GET", "POST"])
def inscription():
    if request.method == "POST":
        pseudo = request.form["pseudo"]
        nom = request.form["nom"]
        prenom = request.form["prenom"]
        mdp = password_ctx.hash(request.form["mdp"])  

        with db.connect() as conn:
            with conn.cursor() as cur:
                try:
                    cur.execute(
                        """
                        INSERT INTO Joueur (Pseudo, Nom, Prenom, mdp)
                        VALUES (%s, %s, %s, %s);
                        """,
                        (pseudo, nom, prenom, mdp)
                    )
                    session["pseudo"] = pseudo
                    flash("Compte créé avec succès !", "success")
                    return redirect(url_for("index"))
                except Exception as e:
                    flash(f"Erreur : l'utilisateur existe déjà !", "danger")
    return render_template("inscription.html")







@app.route("/connexion", methods=["GET", "POST"])
def connexion():
    if request.method == "POST":
        pseudo = request.form["pseudo"]
        mdp = request.form["mdp"]

        with db.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT Pseudo, mdp FROM Joueur WHERE Pseudo = %s;", (pseudo,))
                joueur = cur.fetchone()
                if joueur and password_ctx.identify(joueur.mdp) and password_ctx.verify(mdp, joueur.mdp):
                    session["pseudo"] = joueur.pseudo
                    flash("Connexion réussie.", "success")
                    return redirect(url_for("index"))
                flash("Pseudo ou mot de passe incorrect.", "danger")
    return render_template("connexion.html")






@app.route("/deconnexion")
def deconnexion():
    session.clear()
    flash("Vous êtes déconnecté.", "success")
    return redirect(url_for("index"))











@app.route("/creer_partie", methods=["GET", "POST"])
def creer_partie():
    if "pseudo" not in session:
        flash("Veuillez vous connecter pour créer une partie.", "warning")
        return redirect(url_for("connexion"))
    
    date_ajd = datetime.now().strftime("%Y-%m-%d")
    salles = []
    rulesets = []
    date_partie = request.form.get("date_partie", None)

    with db.connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT Id_ruleset, Nom FROM Ruleset;")
            rulesets = cur.fetchall()

            if request.method == "POST" and date_partie:
                # Rechercher les salles disponibles
                cur.execute(
                    """
                    SELECT s.Id_salle, s.Heure_debut, s.Heure_fin
                    FROM Salle s
                    WHERE s.Id_salle NOT IN (
                        SELECT Id_salle 
                        FROM Partie 
                        WHERE Datep = %s
                    );
                    """,
                    (date_partie,)
                )
                salles = cur.fetchall()

                # Récupérer les champs du formulaire
                nom_partie = request.form.get("nom_partie")
                id_ruleset = request.form.get("id_ruleset")
                id_salle = request.form.get("id_salle")

                # Vérification des champs obligatoires
                if nom_partie and id_salle:
                    try:
                        if not id_ruleset:
                            id_ruleset = None

                        cur.execute(
                            """
                            INSERT INTO Partie (Nom, Datep, Id_ruleset, Id_salle)
                            VALUES (%s, %s, %s, %s)
                            RETURNING Id_partie;
                            """,
                            (nom_partie, date_partie, id_ruleset, id_salle)
                        )
                        id_partie = cur.fetchone()[0]

                        # Ajouter le créateur comme MJ
                        cur.execute(
                            """
                            INSERT INTO Participe (Pseudo, Id_partie, Id_perso, Est_MJ)
                            VALUES (%s, %s, NULL, TRUE);
                            """,
                            (session["pseudo"], id_partie)
                        )
                        conn.commit()
                        flash("Partie créée avec succès ! Vous êtes le MJ.", "success")
                        return redirect(url_for("index"))
                    except Exception as e:
                        conn.rollback()
                        flash(f"Erreur lors de la création de la partie : {e}", "danger")

    return render_template("creer_partie.html", salles=salles, rulesets=rulesets, date_ajd=date_ajd)
































###### REJOINDRE PARTIE#########################################################################


@app.route("/rej_partie", methods=["GET"])
def rej_partie():
    if "pseudo" not in session:
        flash("Veuillez vous connecter pour rejoindre une partie.", "warning")
        return redirect(url_for("connexion"))
    date_ajd = datetime.now().strftime("%Y-%m-%d")
    with db.connect() as conn:
        with conn.cursor() as cur:
            # Récupérer les parties à venir (aujourd'hui ou dans le futur) avec les informations sur les salles
            cur.execute(
                """
                SELECT p.Id_partie, p.Nom AS partie_nom, p.Datep, s.Id_salle, s.Heure_debut, s.Heure_fin
                FROM Partie p
                LEFT JOIN Salle s ON p.Id_salle = s.Id_salle
                WHERE p.Datep >= %s;
                """, (date_ajd,)
            )
            parties = cur.fetchall()

    return render_template("rej_partie.html", parties=parties)














@app.route("/creer_perso/<int:id_partie>", methods=["GET", "POST"])
def creer_perso(id_partie):
    if "pseudo" not in session:
        flash("Veuillez vous connecter pour créer un personnage.", "warning")
        return redirect(url_for("connexion"))

    suggestions = [
        "Thalion", "Eldrin", "Morrigan", "Fenrir", "Drake",
        "Sylvara", "Kael", "Rowan", "Alaric", "Lyra"
    ]

    if request.method == "POST":
        nom_perso = request.form["nom_perso"]
        sexe = request.form["sexe"]
        id_classe = request.form["id_classe"]

        with db.connect() as conn:
            with conn.cursor() as cur:
                try:
                    # Vérification si le joueur est déjà inscrit dans la partie
                    cur.execute(
                        """
                        SELECT 1
                        FROM Participe
                        WHERE Pseudo = %s AND Id_partie = %s;
                        """,
                        (session["pseudo"], id_partie)
                    )
                    deja_rej = cur.fetchone()

                    if deja_rej:
                        flash("Vous êtes déjà inscrit dans cette partie.", "danger")
                        return redirect(url_for("rej_partie"))

                    # Insertion du personnage dans la table Personnage
                    cur.execute(
                        """
                        INSERT INTO Personnage (Nom, Sexe, Point_experience, Id_classe)
                        VALUES (%s, %s, 0, %s)
                        RETURNING Id_perso;
                        """,
                        (nom_perso, sexe, id_classe)
                    )
                    id_perso = cur.fetchone().id_perso

                    # Inscrire le joueur dans la partie avec le personnage créé
                    cur.execute(
                        """
                        INSERT INTO Participe (Pseudo, Id_partie, Id_perso, Est_MJ)
                        VALUES (%s, %s, %s, FALSE);
                        """,
                        (session["pseudo"], id_partie, id_perso)
                    )

                    flash("Personnage créé avec succès ! Veuillez ajouter des compétences.", "success")
                    return redirect(url_for("ajt_comp_lambda", id_perso=id_perso))
                except Exception as e:
                    flash(f"Erreur : {e}", "danger")

    with db.connect() as conn:
        with conn.cursor() as cur:
            try:
                # Récupérer le ruleset de la partie
                cur.execute(
                    """
                    SELECT Id_ruleset
                    FROM Partie
                    WHERE Id_partie = %s;
                    """,
                    (id_partie,)
                )
                ruleset = cur.fetchone()
                if not ruleset:
                    flash("Ruleset introuvable pour cette partie.", "danger")
                    return redirect(url_for("rej_partie"))

                # Récupérer les classes compatibles avec le ruleset
                cur.execute(
                    """
                    SELECT Id_classe, Nom AS classe_nom
                    FROM Classe
                    WHERE Id_ruleset = %s;
                    """,
                    (ruleset.id_ruleset,)
                )
                classes = cur.fetchall()
            except Exception as e:
                flash(f"Erreur lors de la récupération des classes : {e}", "danger")
                classes = []

    return render_template("creer_perso.html", id_partie=id_partie, classes=classes, suggestions=suggestions)




















@app.route("/ajt_comp_lambda/<int:id_perso>", methods=["GET", "POST"])
def ajt_comp_lambda(id_perso):
    if "pseudo" not in session:
        flash("Veuillez vous connecter pour ajouter des compétences.", "warning")
        return redirect(url_for("connexion"))

    with db.connect() as conn:
        with conn.cursor() as cur:
            # Récupérer les informations du personnage
            cur.execute(
                """
                SELECT 
                    p.Id_perso, 
                    p.Nom AS perso_nom, 
                    p.Point_experience, 
                    c.Id_classe, 
                    c.Nom AS classe_nom, 
                    r.Id_ruleset, 
                    r.Nom AS ruleset_nom, 
                    r.NombreMaxComp
                FROM 
                    Personnage p
                JOIN 
                    Classe c ON p.Id_classe = c.Id_classe
                JOIN 
                    Ruleset r ON c.Id_ruleset = r.Id_ruleset
                WHERE 
                    p.Id_perso = %s;
                """,
                (id_perso,)
            )
            personnage = cur.fetchone()

            if not personnage:
                flash("Personnage introuvable.", "danger")
                return render_template("error.html", message="Personnage introuvable.")

            # Récupérer les compétences génériques disponibles
            cur.execute(
                """
                SELECT cg.Id_competences_generiques, cg.Nom
                FROM Competences_generiques cg
                WHERE cg.Id_ruleset = %s
                AND cg.Id_competences_generiques NOT IN (
                    SELECT Id_competences_generiques FROM Possede WHERE Id_perso = %s
                );
                """,
                (personnage.id_ruleset, id_perso)
            )
            competences_generiques = cur.fetchall()

            # Récupérer les caractéristiques compatibles avec le ruleset
            cur.execute(
                """
                SELECT a.Nom
                FROM Accorde a
                WHERE a.Id_ruleset = %s
                AND a.Nom NOT IN (
                    SELECT Nom FROM Dispose WHERE Id_perso = %s
                );
                """,
                (personnage.id_ruleset, id_perso)
            )
            caracteristiques = cur.fetchall()

    if request.method == "POST":
        # Récupérer les données du formulaire
        selection_competences_generiques = request.form.getlist("competences_generiques")
        caracteristiques_valeur = {
            cle: val
            for cle, val in request.form.items()
            if cle.startswith("caracteristique_")
        }

        total_selection = len(selection_competences_generiques)
        if personnage.nombremaxcomp is not None and total_selection > personnage.nombremaxcomp:
            flash(
                f"Le nombre total de compétences sélectionnées ({total_selection}) dépasse la limite autorisée de {personnage.nombremaxcomp}.",
                "danger"
            )
            return render_template(
                "ajt_comp_lambda.html",
                personnage=personnage,
                competences_generiques=competences_generiques,
                caracteristiques=caracteristiques
            )

        with db.connect() as conn:
            with conn.cursor() as cur:
                try:
                    # Ajouter les compétences génériques sélectionnées
                    for competence_id in selection_competences_generiques:
                        cur.execute(
                            """
                            INSERT INTO Possede (Id_perso, Id_competences_generiques)
                            VALUES (%s, %s);
                            """,
                            (id_perso, competence_id)
                        )

                    # Ajouter les caractéristiques sélectionnées avec leurs valeurs
                    for caracteristique, val in caracteristiques_valeur.items():
                        caracteristique_nom = caracteristique.replace("caracteristique_", "")
                        cur.execute(
                            """
                            INSERT INTO Dispose (Id_perso, Nom, Valeur)
                            VALUES (%s, %s, %s);
                            """,
                            (id_perso, caracteristique_nom, val)
                        )

                    flash("Compétences et caractéristiques ajoutées avec succès !", "success")
                    return redirect(url_for("index"))
                except Exception as e:
                    flash(f"Erreur lors de l'ajout des compétences ou caractéristiques : {e}", "danger")

    return render_template(
        "ajt_comp_lambda.html",
        personnage=personnage,
        competences_generiques=competences_generiques,
        caracteristiques=caracteristiques
    )









##################################################################################################################






















#########################################PERSONNAGES###############################################################










@app.route("/mes_personnages", methods=["GET", "POST"])
def mes_personnages():
    if "pseudo" not in session:
        flash("Veuillez vous connecter pour accéder à vos personnages.", "warning")
        return redirect(url_for("connexion"))

    pseudo = session["pseudo"]
    with db.connect() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                action = request.form.get("action")

                if action == "supprimer":
                    id_perso = request.form.get("id_perso")
                    try:
                        # Supprimer toutes les données associées au personnage
                        cur.execute("DELETE FROM Dispose WHERE Id_perso = %s;", (id_perso,))
                        cur.execute("DELETE FROM Possede WHERE Id_perso = %s;", (id_perso,))
                        cur.execute("DELETE FROM Beneficie WHERE Id_perso = %s;", (id_perso,))
                        cur.execute("DELETE FROM Participe WHERE Id_perso = %s;", (id_perso,))
                        cur.execute("DELETE FROM Personnage WHERE Id_perso = %s;", (id_perso,))
                        conn.commit()
                        flash("Personnage supprimé avec succès.", "success")
                    except Exception as e:
                        conn.rollback()
                        flash(f"Erreur lors de la suppression du personnage : {e}", "danger")

            # Récupérer les personnages de l'utilisateur
            cur.execute(
                """
                SELECT 
                    p.Id_perso, 
                    p.Nom AS perso_nom, 
                    p.Point_experience, 
                    c.Id_classe, 
                    c.Nom AS classe_nom, 
                    r.Id_ruleset, 
                    r.Nom AS ruleset_nom, 
                    pt.Nom AS partie_nom
                FROM Personnage p
                JOIN Classe c ON p.Id_classe = c.Id_classe
                JOIN Ruleset r ON c.Id_ruleset = r.Id_ruleset
                LEFT JOIN Participe pr ON pr.Id_perso = p.Id_perso
                LEFT JOIN Partie pt ON pr.Id_partie = pt.Id_partie
                WHERE pr.Pseudo = %s;
                """,
                (pseudo,)
            )
            personnages = cur.fetchall()

            # Récupération des compétences et caractéristiques de chaque personnage
            details = []
            for personnage in personnages:
                cur.execute(
                    """
                    SELECT cg.Nom AS competence_generique
                    FROM Possede po
                    JOIN Competences_generiques cg ON po.Id_competences_generiques = cg.Id_competences_generiques
                    WHERE po.Id_perso = %s;
                    """,
                    (personnage.id_perso,)
                )
                competences_generiques = cur.fetchall()

                cur.execute(
                    """
                    SELECT cc.Nom AS competence_classe
                    FROM Beneficie b
                    JOIN Competences_de_Classe cc ON b.Id_competences_classe = cc.Id_competences_classe
                    WHERE b.Id_perso = %s;
                    """,
                    (personnage.id_perso,)
                )
                competences_classe = cur.fetchall()

                # Récupérer l'expérience restante pour la prochaine compétence de classe
                cur.execute(
                    """
                    SELECT MIN(cc.Seuil_experience) - %s AS experience_restante
                    FROM Competences_de_Classe cc
                    WHERE cc.Id_classe = %s
                    AND cc.Seuil_experience > %s;
                    """,
                    (personnage.point_experience, personnage.id_classe, personnage.point_experience)
                )
                resultat = cur.fetchone()
                if resultat and resultat[0] is not None and resultat[0] > 0:
                    experience_restante = resultat[0]
                else:
                    experience_restante = None

                cur.execute(
                    """
                    SELECT d.Nom AS caracteristique, d.Valeur
                    FROM Dispose d
                    WHERE d.Id_perso = %s;
                    """,
                    (personnage.id_perso,)
                )
                caracteristiques = cur.fetchall()

                details.append({
                    "personnage": personnage,
                    "competences_generiques": competences_generiques,
                    "competences_classe": competences_classe,
                    "experience_restante": experience_restante,
                    "caracteristiques": caracteristiques,
                })

    return render_template("mes_personnages.html", details=details)




@app.route("/modifier_competences/<int:id_perso>", methods=["GET", "POST"])
def modifier_competences(id_perso):
    if "pseudo" not in session:
        flash("Veuillez vous connecter pour modifier les compétences.", "warning")
        return redirect(url_for("connexion"))

    pseudo = session["pseudo"]

    with db.connect() as conn:
        with conn.cursor() as cur:
            nombremaxcomp = None

            # Récupérer le nombre maximal de compétences autorisées pour le personnage
            cur.execute(
                """
                SELECT r.NombreMaxComp
                FROM Personnage p
                JOIN Classe c ON p.Id_classe = c.Id_classe
                JOIN Ruleset r ON c.Id_ruleset = r.Id_ruleset
                WHERE p.Id_perso = %s;
                """,
                (id_perso,)
            )
            resultat = cur.fetchone()
            if resultat:
                nombremaxcomp = resultat[0]

            if request.method == "POST":
                selectioncg = request.form.getlist("competences_generiques")
                selectioncc = request.form.getlist("competences_classe")

                total_selection = len(selectioncg) + len(selectioncc)

                # Vérifier si le total dépasse le nombre maximum
                if nombremaxcomp is not None and total_selection > nombremaxcomp:
                    flash(
                        f"Le total de compétences sélectionnées ({total_selection}) dépasse la limite autorisée ({nombremaxcomp}).",
                        "danger",
                    )
                else:
                    try:
                        # Supprimer les compétences actuelles
                        cur.execute("DELETE FROM Possede WHERE Id_perso = %s;", (id_perso,))
                        cur.execute("DELETE FROM Beneficie WHERE Id_perso = %s;", (id_perso,))

                        # Ajouter les nouvelles compétences génériques
                        for competence_id in selectioncg:
                            cur.execute(
                                """
                                INSERT INTO Possede (Id_perso, Id_competences_generiques)
                                VALUES (%s, %s);
                                """,
                                (id_perso, competence_id)
                            )

                        # Ajouter les nouvelles compétences de classe
                        for competence_id in selectioncc:
                            cur.execute(
                                """
                                INSERT INTO Beneficie (Id_perso, Id_competences_classe)
                                VALUES (%s, %s);
                                """,
                                (id_perso, competence_id)
                            )

                        conn.commit()
                        flash("Compétences mises à jour avec succès.", "success")
                    except Exception as e:
                        conn.rollback()
                        flash(f"Erreur lors de la mise à jour des compétences : {e}", "danger")

            # Récupérer toutes les compétences génériques disponibles
            cur.execute(
                """
                SELECT cg.Id_competences_generiques, cg.Nom
                FROM Competences_generiques cg
                WHERE cg.Id_ruleset = (
                    SELECT r.Id_ruleset
                    FROM Personnage p
                    JOIN Classe c ON p.Id_classe = c.Id_classe
                    JOIN Ruleset r ON c.Id_ruleset = r.Id_ruleset
                    WHERE p.Id_perso = %s
                );
                """,
                (id_perso,)
            )
            toutes_cg = cur.fetchall()

            # Récupérer toutes les compétences de classe disponibles
            cur.execute(
                """
                SELECT cc.Id_competences_classe, cc.Nom, cc.Seuil_experience
                FROM Competences_de_Classe cc
                WHERE cc.Id_classe = (
                    SELECT c.Id_classe
                    FROM Personnage p
                    JOIN Classe c ON p.Id_classe = c.Id_classe
                    WHERE p.Id_perso = %s
                )
                AND cc.Seuil_experience <= (
                    SELECT Point_experience
                    FROM Personnage
                    WHERE Id_perso = %s
                );
                """,
                (id_perso, id_perso)
            )
            toutes_cc = cur.fetchall()

            # Récupérer les compétences actuellement possédées
            cur.execute(
                """
                SELECT po.Id_competences_generiques
                FROM Possede po
                WHERE po.Id_perso = %s;
                """,
                (id_perso,)
            )
            cg_actuel = [row[0] for row in cur.fetchall()]

            cur.execute(
                """
                SELECT b.Id_competences_classe
                FROM Beneficie b
                WHERE b.Id_perso = %s;
                """,
                (id_perso,)
            )
            cc_actuel = [row[0] for row in cur.fetchall()]

    return render_template(
        "modifier_competences.html",
        id_perso=id_perso,
        nombremaxcomp=nombremaxcomp,
        toutes_cg=toutes_cg,
        toutes_cc=toutes_cc,
        cg_actuel=cg_actuel,
        cc_actuel=cc_actuel,
    )










#########################################################################################################






############################PARTIE MJ#####################################################################















@app.route("/mj_tableaubord", methods=["GET", "POST"])
def mj_tableaubord():
    if "pseudo" not in session:
        flash("Veuillez vous connecter pour accéder à votre tableau de bord MJ.", "warning")
        return redirect(url_for("connexion"))

    pseudo = session["pseudo"]

    with db.connect() as conn:
        with conn.cursor() as cur:
            # Récupérer les parties que le MJ gère
            cur.execute(
                """
                SELECT DISTINCT p.Id_partie, p.Nom AS partie_nom, p.Datep, r.Nom AS ruleset_nom, 
                                s.Id_salle, s.Heure_debut, s.Heure_fin
                FROM Partie p
                JOIN Participe pa ON p.Id_partie = pa.Id_partie
                LEFT JOIN Ruleset r ON p.Id_ruleset = r.Id_ruleset
                LEFT JOIN Salle s ON p.Id_salle = s.Id_salle
                WHERE pa.Pseudo = %s AND pa.Est_MJ = TRUE;
                """,
                (pseudo,)
            )
            parties_mj = cur.fetchall()

            # Récupérer les joueurs pour chaque partie
            joueurs_par_partie = {}
            for partie in parties_mj:
                cur.execute(
                    """
                    SELECT pa.Id_participe, pa.Pseudo, p.Id_perso, p.Nom AS perso_nom
                    FROM Participe pa
                    LEFT JOIN Personnage p ON pa.Id_perso = p.Id_perso
                    WHERE pa.Id_partie = %s AND pa.Est_MJ = FALSE;
                    """,
                    (partie.id_partie,)
                )
                joueurs_par_partie[partie.id_partie] = cur.fetchall()

    if request.method == "POST":
        action = request.form.get("action")

        if action == "exclure":
            id_participe = request.form.get("id_participe")
            id_perso = request.form.get("id_perso")
            with db.connect() as conn:
                with conn.cursor() as cur:
                    try:
                        # Supprimer les entrées associées au personnage
                        if id_perso:
                            cur.execute("DELETE FROM Dispose WHERE Id_perso = %s;", (id_perso,))
                            cur.execute("DELETE FROM Possede WHERE Id_perso = %s;", (id_perso,))
                            cur.execute("DELETE FROM Beneficie WHERE Id_perso = %s;", (id_perso,))
                            cur.execute("DELETE FROM Participe WHERE Id_participe = %s;", (id_participe,))
                            cur.execute("DELETE FROM Personnage WHERE Id_perso = %s;", (id_perso,))
                        
                        conn.commit()
                        flash("Joueur et son personnage exclus avec succès.", "success")
                    except Exception as e:
                        conn.rollback()
                        flash(f"Erreur lors de l'exclusion du joueur : {e}", "danger")

        elif action == "supprimer":
            id_partie = request.form.get("id_partie")
            with db.connect() as conn:
                with conn.cursor() as cur:
                    try:
                        # Supprimer les personnages associés à la partie
                        cur.execute(
                            """
                            DELETE FROM Dispose WHERE Id_perso IN (
                                SELECT Id_perso FROM Participe WHERE Id_partie = %s
                            );
                            """,
                            (id_partie,)
                        )
                        cur.execute(
                            """
                            DELETE FROM Possede WHERE Id_perso IN (
                                SELECT Id_perso FROM Participe WHERE Id_partie = %s
                            );
                            """,
                            (id_partie,)
                        )
                        cur.execute(
                            """
                            DELETE FROM Beneficie WHERE Id_perso IN (
                                SELECT Id_perso FROM Participe WHERE Id_partie = %s
                            );
                            """,
                            (id_partie,)
                        )
                        cur.execute("DELETE FROM Participe WHERE Id_partie = %s;", (id_partie,))
                        cur.execute(
                            """
                            DELETE FROM Personnage WHERE Id_perso IN (
                                SELECT Id_perso FROM Participe WHERE Id_partie = %s
                            );
                            """,
                            (id_partie,)
                        )
                        


                        # Supprimer la partie
                        cur.execute("DELETE FROM Partie WHERE Id_partie = %s;", (id_partie,))
                        conn.commit()
                        flash("Partie et toutes ses données associées supprimées avec succès.", "success")
                        return redirect(url_for("index"))
                    except Exception as e:
                        conn.rollback()
                        flash(f"Erreur lors de la suppression de la partie : {e}", "danger")

    return render_template("mj_tableaubord.html", parties_mj=parties_mj, joueurs_par_partie=joueurs_par_partie)




















@app.route("/creer_perso_mj/<int:id_partie>", methods=["GET", "POST"])
def creer_perso_mj(id_partie):
    if "pseudo" not in session:
        flash("Veuillez vous connecter pour ajouter un personnage.", "warning")
        return redirect(url_for("connexion"))

    pseudo = session["pseudo"]
    suggestions = ["Thalion", "Eldrin", "Morrigan", "Fenrir", "Drake", "Sylvara", "Kael", "Rowan", "Alaric", "Lyra"]

    with db.connect() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                nom_perso = request.form["nom_perso"]
                sexe = request.form["sexe"]
                id_classe = request.form["id_classe"]

                try:
                    # Création du personnage
                    cur.execute(
                        """
                        INSERT INTO Personnage (Nom, Sexe, Point_experience, Id_classe)
                        VALUES (%s, %s, 0, %s)
                        RETURNING Id_perso;
                        """,
                        (nom_perso, sexe, id_classe)
                    )
                    id_perso = cur.fetchone().id_perso

                    # Ajouter le personnage à la partie
                    cur.execute(
                        """
                        INSERT INTO Participe (Pseudo, Id_partie, Id_perso, Est_MJ)
                        VALUES (%s, %s, %s, TRUE);
                        """,
                        (pseudo, id_partie, id_perso)
                    )

                    flash("Personnage créé avec succès ! Veuillez ajouter des compétences.", "success")
                    return redirect(url_for("ajt_comp_mj", id_perso=id_perso))
                except Exception as e:
                    flash(f"Erreur lors de la création du personnage : {e}", "danger")

            # Récupérer les classes compatibles avec le ruleset de la partie
            cur.execute(
                """
                SELECT c.Id_classe, c.Nom AS classe_nom
                FROM Classe c
                JOIN Partie p ON c.Id_ruleset = p.Id_ruleset
                WHERE p.Id_partie = %s;
                """,
                (id_partie,)
            )
            classes = cur.fetchall()

    return render_template("creer_perso_mj.html", id_partie=id_partie, classes=classes, suggestions=suggestions)




@app.route("/ajt_comp_mj/<int:id_perso>", methods=["GET", "POST"])
def ajt_comp_mj(id_perso):
    if "pseudo" not in session:
        flash("Veuillez vous connecter pour ajouter des compétences.", "warning")
        return redirect(url_for("connexion"))

    with db.connect() as conn:
        with conn.cursor() as cur:
            # Récupérer les informations du personnage
            cur.execute(
                """
                SELECT 
                    p.Id_perso, 
                    p.Nom AS perso_nom, 
                    p.Point_experience, 
                    c.Id_classe, 
                    c.Nom AS classe_nom, 
                    r.Id_ruleset, 
                    r.Nom AS ruleset_nom, 
                    r.NombreMaxComp
                FROM 
                    Personnage p
                JOIN 
                    Classe c ON p.Id_classe = c.Id_classe
                JOIN 
                    Ruleset r ON c.Id_ruleset = r.Id_ruleset
                WHERE 
                    p.Id_perso = %s;
                """,
                (id_perso,)
            )
            personnage = cur.fetchone()

            if not personnage:
                flash("Personnage introuvable.", "danger")
                return render_template("error.html", message="Personnage introuvable.")

            # Récupérer les compétences génériques disponibles
            cur.execute(
                """
                SELECT cg.Id_competences_generiques, cg.Nom
                FROM Competences_generiques cg
                WHERE cg.Id_ruleset = %s
                AND cg.Id_competences_generiques NOT IN (
                    SELECT Id_competences_generiques FROM Possede WHERE Id_perso = %s
                );
                """,
                (personnage.id_ruleset, id_perso)
            )
            competences_generiques = cur.fetchall()

            # Récupérer les caractéristiques compatibles avec le ruleset via Accorde
            cur.execute(
                """
                SELECT a.Nom
                FROM Accorde a
                WHERE a.Id_ruleset = %s
                AND a.Nom NOT IN (
                    SELECT Nom FROM Dispose WHERE Id_perso = %s
                );
                """,
                (personnage.id_ruleset, id_perso)
            )
            caracteristiques = cur.fetchall()

    if request.method == "POST":
        # Récupérer les données du formulaire
        selection_competences_generiques = request.form.getlist("competences_generiques")
        caracteristiques_valeur = {
            cle: val
            for cle, val in request.form.items()
            if cle.startswith("caracteristique_")
        }

        total_selection = len(selection_competences_generiques)
        if personnage.nombremaxcomp is not None and total_selection > personnage.nombremaxcomp:
            flash(
                f"Le nombre total de compétences sélectionnées ({total_selection}) dépasse la limite autorisée de {personnage.nombremaxcomp}.",
                "danger"
            )
            return render_template(
                "ajt_comp_mj.html",
                personnage=personnage,
                competences_generiques=competences_generiques,
                caracteristiques=caracteristiques
            )

        with db.connect() as conn:
            with conn.cursor() as cur:
                try:
                    # Ajouter les compétences génériques sélectionnées
                    for competence_id in selection_competences_generiques:
                        cur.execute(
                            """
                            INSERT INTO Possede (Id_perso, Id_competences_generiques)
                            VALUES (%s, %s);
                            """,
                            (id_perso, competence_id)
                        )

                    # Ajouter les caractéristiques sélectionnées avec leurs valeurs
                    for caracteristique, val in caracteristiques_valeur.items():
                        caracteristique_nom = caracteristique.replace("caracteristique_", "")
                        cur.execute(
                            """
                            INSERT INTO Dispose (Id_perso, Nom, Valeur)
                            VALUES (%s, %s, %s);
                            """,
                            (id_perso, caracteristique_nom, val)
                        )

                    flash("Compétences et caractéristiques ajoutées avec succès !", "success")
                    return redirect(url_for("mj_tableaubord"))
                except Exception as e:
                    flash(f"Erreur lors de l'ajout des compétences ou caractéristiques : {e}", "danger")

    return render_template(
        "ajt_comp_mj.html",
        personnage=personnage,
        competences_generiques=competences_generiques,
        caracteristiques=caracteristiques
    )










################################################################################









if __name__ == "__main__":
    app.run(debug=True)
