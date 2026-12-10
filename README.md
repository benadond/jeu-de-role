# Jeu de Rôles

Application web de gestion de parties de **jeu de rôle sur table**, réalisée en Python avec Flask et PostgreSQL.

Elle est pensée pour un club de jeu de rôle : les joueurs créent leurs personnages en respectant les règles du jeu choisi, et les maîtres du jeu (MJ) organisent les séances, les salles et les participants.

Projet de base de données réalisé en décembre 2024 par David Benadon et Nicolas Lequin, en deuxième année de CPES (classe préparatoire en partenariat avec l'Université Gustave Eiffel, licence mathématiques-informatique). Le rapport complet est dans [`Rapport.pdf`](Rapport.pdf).

## Sommaire

1. [Fonctionnalités](#fonctionnalités)
2. [Règles du jeu gérées](#règles-du-jeu-gérées)
3. [Base de données](#base-de-données)
4. [Choix techniques](#choix-techniques)
5. [Installation](#installation)
6. [Organisation du dépôt](#organisation-du-dépôt)
7. [Auteurs](#auteurs)

## Fonctionnalités

**Compte**
- Inscription avec pseudo, nom, prénom et mot de passe. Les mots de passe sont chiffrés avec bcrypt.
- Connexion et déconnexion.

**Joueur**
- Rejoindre une partie parmi celles proposées.
- Créer un personnage pour cette partie : nom, sexe et classe, parmi les classes autorisées par les règles de la partie.
- Choisir les valeurs des caractéristiques et les compétences génériques, dans la limite fixée par les règles.
- Consulter ses personnages, leur expérience et l'expérience restante avant la prochaine compétence de classe.
- Modifier les compétences d'un personnage : celles déjà acquises sont pré-cochées.
- Supprimer un personnage, avec toutes ses données.

**Maître du jeu**
- Créer une partie : nom, date, règles du jeu et salle. Seules les salles libres à cette date sont proposées.
- Tableau de bord des parties qu'il anime.
- Exclure un joueur, ce qui retire aussi son personnage.
- Créer autant de personnages qu'il le souhaite dans sa propre partie.
- Supprimer une partie et tous les personnages associés.

Chaque action affiche un message de confirmation ou d'erreur compréhensible, plutôt qu'une erreur du serveur.

## Règles du jeu gérées

Chaque partie suit un **ruleset** (Donjons et Dragons, L'Appel de Cthulhu, Pathfinder, Berserk…), qui définit :
- les classes de personnage disponibles ;
- les caractéristiques autorisées ;
- les compétences génériques et leur nombre maximum ;
- les compétences de classe, débloquées à partir d'un seuil d'expérience.

Une partie peut aussi être « libre », sans ruleset.

Un joueur ne peut avoir qu'un seul personnage par partie, alors que le MJ peut en créer plusieurs dans la sienne. Cette règle est vérifiée en Python plutôt que par une contrainte SQL, qui aurait bloqué le cas du MJ.

## Base de données

Schéma relationnel (clés étrangères en italique) :

| Table | Colonnes |
|---|---|
| Joueur | **Pseudo**, Nom, Prénom, mdp |
| Personnage | **Id_perso**, Nom, Sexe, Point_experience, *Id_classe* |
| Classe | **Id_classe**, Nom, *Id_ruleset* |
| Ruleset | **Id_ruleset**, Nom, NombreMaxComp |
| Caracteristiques | **Nom** |
| Competences_de_Classe | **Id_competences_classe**, Nom, Seuil_experience, *Id_classe* |
| Competences_generiques | **Id_competences_generiques**, Nom, *Id_ruleset* |
| Partie | **Id_partie**, Nom, Datep, *Id_ruleset*, *Id_salle* |
| Salle | **Id_salle**, Heure_debut, Heure_fin |
| Participe | **Id_participe**, *Pseudo*, *Id_perso*, *Id_partie*, Est_MJ |
| Possede | **Id_possede**, *Id_perso*, *Id_competences_generiques* |
| Dispose | **Id_dispose**, *Id_perso*, *Nom*, Valeur |
| Accorde | **Nom**, *Id_ruleset* |
| Beneficie | ***Id_perso***, ***Id_competences_classe*** |

Quelques choix de conception :
- identifiants en `serial`, pour qu'ils s'incrémentent automatiquement ;
- `CHECK` sur le sexe du personnage et valeur par défaut de 0 pour l'expérience ;
- pour `Participe`, `Possede` et `Dispose`, une clé primaire simple plus une contrainte `UNIQUE`, au lieu d'une clé sur trois colonnes, afin d'autoriser des valeurs nulles (un joueur peut assister à une partie sans personnage) ;
- à la fin de `dump.sql`, les séquences des `serial` sont resynchronisées après l'insertion des données de démonstration.

## Choix techniques

- **Flask** pour les pages et les formulaires, avec des templates Jinja2 et Bootstrap.
- **PostgreSQL** et **psycopg2** : toutes les requêtes sont écrites en SQL et paramétrées, ce qui protège des injections SQL.
- Des `LEFT JOIN` pour afficher aussi les parties sans ruleset ni salle.
- Des sous-requêtes pour calculer l'expérience restante avant la prochaine compétence de classe, avec une gestion du cas où toutes les compétences sont déjà acquises.
- Les messages `flash` de Flask pour guider l'utilisateur.

## Installation

Prérequis : Python 3.10 ou plus et PostgreSQL.

1. Créer la base et charger les données :

```bash
createdb jeu_de_role
psql -d jeu_de_role -f dump.sql
```

2. Installer les dépendances :

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

3. Indiquer les paramètres de connexion, puis lancer l'application :

```bash
export PGDATABASE=jeu_de_role PGUSER=postgres PGPASSWORD=votre_mot_de_passe
export SECRET_KEY=une_cle_secrete
.venv/bin/flask --app main run
```

L'application est ensuite disponible sur http://127.0.0.1:5000.

`dump.sql` contient des rulesets, des classes, des compétences, des salles, des parties et des personnages de démonstration. Les joueurs de démonstration sont fictifs et n'ont pas de mot de passe utilisable : pour se connecter, il faut créer un compte depuis la page d'inscription.

## Organisation du dépôt

```text
main.py            routes Flask et logique de l'application
db.py              connexion à PostgreSQL
dump.sql           création des tables et données de démonstration
templates/         pages HTML (Jinja2 et Bootstrap)
Rapport.pdf        rapport du projet : mode d'emploi, schémas, explications
requirements.txt   dépendances Python
```

## Auteurs

David Benadon et Nicolas Lequin
