DROP TABLE IF EXISTS Ruleset CASCADE;
DROP TABLE IF EXISTS Caracteristiques CASCADE;
DROP TABLE IF EXISTS Classe CASCADE;
DROP TABLE IF EXISTS Personnage CASCADE;
DROP TABLE IF EXISTS Accorde CASCADE;
DROP TABLE IF EXISTS Competences_de_Classe CASCADE;
DROP TABLE IF EXISTS Competences_generiques CASCADE;
DROP TABLE IF EXISTS Joueur CASCADE;
DROP TABLE IF EXISTS Salle CASCADE;
DROP TABLE IF EXISTS Partie CASCADE;
DROP TABLE IF EXISTS Possede CASCADE;
DROP TABLE IF EXISTS Dispose CASCADE;
DROP TABLE IF EXISTS Beneficie CASCADE;
DROP TABLE IF EXISTS Participe CASCADE;





CREATE TABLE Ruleset (
Id_ruleset serial PRIMARY KEY,
Nom varchar(50) NOT NULL,
NombreMaxComp int
);

CREATE TABLE Caracteristiques (
Nom varchar(50) PRIMARY KEY
);

CREATE TABLE Classe (
Id_classe serial PRIMARY KEY,
Nom varchar(50) NOT NULL,
Id_ruleset int,
FOREIGN KEY (Id_Ruleset) REFERENCES Ruleset(Id_Ruleset)
);

CREATE TABLE Personnage (
Id_perso serial PRIMARY KEY,
Nom varchar(25),
Sexe char(1) CHECK (Sexe IN ('M', 'F')),
Point_experience int default 0,
Id_classe int,
FOREIGN KEY (Id_classe) REFERENCES Classe(Id_classe)
);

CREATE TABLE Accorde (
Nom varchar(25) PRIMARY KEY,
Id_ruleset int,
FOREIGN KEY (Id_ruleset) REFERENCES Ruleset(Id_ruleset)
);

CREATE TABLE Competences_de_Classe (
Id_competences_classe serial PRIMARY KEY,
Nom varchar(50) NOT NULL,
Seuil_experience int,
Id_classe int,
FOREIGN KEY (Id_classe) REFERENCES Classe(Id_classe)
);

CREATE TABLE Competences_generiques (
Id_competences_generiques serial PRIMARY KEY,
Nom varchar(50) NOT NULL,
Id_ruleset int,
FOREIGN KEY (Id_Ruleset) REFERENCES Ruleset(Id_Ruleset)
);

CREATE TABLE Joueur (
Pseudo varchar(20) PRIMARY KEY,
Nom varchar(50) NOT NULL,
Prenom varchar(50) NOT NULL,
mdp text NOT NULL
);

CREATE TABLE Salle (
Id_salle serial PRIMARY KEY,
Heure_debut time NOT NULL,
Heure_fin time NOT NULL
);


CREATE TABLE Partie (
Id_partie serial PRIMARY KEY,
Nom varchar(50) NOT NULL,
Datep Date,
Id_ruleset int,
Id_salle int,
FOREIGN KEY (Id_Ruleset) REFERENCES Ruleset(Id_Ruleset),
FOREIGN KEY (Id_salle) REFERENCES Salle(Id_salle)
);

CREATE TABLE Possede (
Id_possede serial PRIMARY KEY,
Id_perso int,
Id_competences_generiques int,
FOREIGN KEY (Id_competences_generiques) REFERENCES Competences_generiques(Id_competences_generiques),
FOREIGN KEY (Id_perso) REFERENCES Personnage(Id_perso),
UNIQUE(Id_perso,Id_competences_generiques)
);

CREATE TABLE Dispose (
Id_dispose serial PRIMARY KEY,
Id_perso int,
Nom varchar(50),
Valeur serial,
FOREIGN KEY (Id_perso) REFERENCES Personnage(Id_perso),
FOREIGN KEY (Nom) REFERENCES Caracteristiques(Nom),
UNIQUE(Id_Perso, Nom)
);


CREATE TABLE Beneficie (
Id_perso int,
Id_competences_classe int,
FOREIGN KEY (Id_perso) REFERENCES Personnage(Id_perso),
FOREIGN KEY (Id_competences_classe) REFERENCES Competences_de_Classe (Id_competences_classe),
PRIMARY KEY (Id_perso, Id_competences_classe)
);

CREATE TABLE Participe (
Id_participe serial,
Pseudo varchar(50) NOT NULL,
Id_perso int,
Id_partie int NOT NULL,
Est_MJ boolean,
FOREIGN KEY (pseudo) REFERENCES Joueur(pseudo),
FOREIGN KEY (Id_perso) REFERENCES Personnage(Id_perso),
FOREIGN KEY (Id_partie) REFERENCES Partie(Id_partie),
PRIMARY KEY (Id_participe),
UNIQUE(Id_perso, Id_partie)
);

---insertion des informations---


INSERT INTO Ruleset (Id_ruleset, Nom, NombreMaxComp) VALUES
    (1, 'Donjons et Dragons', 2),
    (2, 'L''appel de Cthulhu', 3),
    (3, 'Pathfinder', NULL),
    (4, 'Berserk',1) ;




INSERT INTO Caracteristiques (Nom) VALUES
    ('Force'),
    ('Dextérité'),
    ('Constitution'),
    ('Intelligence'),
    ('Sagesse'),
    ('Charisme'),
    ('Reflexe'),
    ('Santé Mentale');
   
INSERT INTO accorde (Nom, Id_ruleset) VALUES
    ('Force', 1),
    ('Dextérité', 1),
    ('Constitution', 1),
    ('Intelligence', 1),
    ('Sagesse', 2),
    ('Charisme', 2),
    ('Reflexe', 3),
    ('Santé Mentale', 3);

-- classes pour chaque ruleset
INSERT INTO Classe (Id_classe, Nom, Id_ruleset) VALUES
    (1, 'Paladin', NULL),
    (2, 'Voleur', 1),
    (3, 'Magicien', 2),
    (4, 'Druide', 2),
    (5, 'Médecin', 3),
    (6, 'Guerrier', 3);

INSERT INTO Competences_de_Classe (Id_competences_classe, Nom, Seuil_experience, Id_classe) VALUES
    (1, 'Intimidation', 9000, 1),
    (2, 'Persuasion', 3000, 2),
    (3, 'Discernement', 1000, 3),
    (4, 'Nature', 1500, 4),
    (5, 'Médecine', 2000, 5),
    (6, 'Survie', 500, 6);

-- Insertion des compétences génériques spécifiques à chaque ruleset
INSERT INTO Competences_generiques (Id_competences_generiques, Nom, Id_ruleset) VALUES
    (1, 'Equitation', 1),
    (2, 'Escalade', 2),
    (3, 'Athletisme', 2),
    (4, 'Charisme',3),
    (5, 'Negociation', 3);


INSERT INTO Joueur (Pseudo, Nom, Prenom, mdp) VALUES
    -- joueurs fictifs de démonstration ; pour se connecter, créer un compte depuis la page d'inscription
    ('arthur77', 'Martin', 'Arthur', '!'),
    ('lea93', 'Moreau', 'Léa', '!'),
    ('lucas_mj', 'Bernard', 'Lucas', '!'),
    ('emma77', 'Petit', 'Emma', '!'),
    ('hugo_d', 'Durand','Hugo','!') ;


INSERT INTO Personnage (Id_perso, Nom, Sexe, Point_experience, Id_classe) VALUES
    (1, 'Maethellyn', 'M', 9500, 1),
    (2, 'Dentdragon', 'M', 4500, 2),
    (3, 'Stoneforge', 'M', 11000, 3),
    (4, 'Galadonif', 'M', 2000, 4),
    (5, 'Shaw', 'M', 2500, 5),
    (6, 'Tarmikos', 'F', 700, 6),
    (7, 'Lightfingers', 'F', 0, NULL);

-- Attribution de compétences génériques aux personnages
INSERT INTO Possede (Id_possede, Id_perso, Id_competences_generiques) VALUES
    (1, 1, 1),
    (2, 2, 2),
    (3, 4, 3),
    (4, 3, 1),
    (5, 4, 1),
    (6, 2, NULL),
    (7, 6, 4);

-- Définition des valeurs de caractéristiques pour chaque personnage
INSERT INTO Dispose (Id_dispose, Id_perso, Nom, Valeur) VALUES
    (1, 1, 'Force', 18),
    (2, 1, 'Dextérité', 15),
    (3, 2, 'Dextérité', 20),
    (4, 2, 'Constitution', 14),
    (5, 3, 'Intelligence', 25),
    (6, 4, 'Reflexe', 12),
    (7, 5, 'Santé Mentale', 16),
    (8, 6, 'Charisme', 14);

-- Association des compétences de classe à chaque personnage
INSERT INTO Beneficie (Id_perso, Id_competences_classe) VALUES
    (1, 1),
    (2, 2),
    (3, 3),
    (4, 4),
    (5, 5),
    (6, 6);

INSERT INTO Salle (Id_salle, Heure_fin, Heure_debut) VALUES
    (1, '18:00', '15:00'),
    (2, '20:00', '17:00'),
    (3, '22:00', '19:00'),
    (4, '23:30', '20:00');

INSERT INTO Partie (Id_partie, Nom, Datep, Id_ruleset, Id_salle) VALUES
    (1, 'les Catacombes Tordues', '2025-10-01', 1, 1),
    (2, 'la Cave Ombragée', '2025-10-08', 2, 2),
    (3, 'Partie libre', '2025-10-15', NULL, 3), --- insertion d'une partie sans ruleset donc d'une partie libre
    (4, 'Quête Solitaire', '2025-11-01', 1, NULL),
    (5, 'Quête du dragon','2025-11-01', 1, 3),
    (6, 'Quête de l arche perdu','2026-11-30', 1, 2);

-- Inscription des joueurs et personnages aux séances avec ruleset
INSERT INTO Participe (Id_Participe, Pseudo, Id_perso, Id_partie, Est_MJ) VALUES
    (1, 'arthur77', 1, 1, FALSE),
    (2, 'lea93', 2, 1, TRUE),
    (3, 'emma77', 3, 1, FALSE),
    (4, 'arthur77', 4, 2, TRUE),
    (5, 'lea93', 5, 2, FALSE),
    (6, 'emma77', NULL, 2, FALSE), -- emma assiste sans jouer de personnage
    (7, 'lucas_mj', NULL, 2, FALSE), -- lucas_mj assiste sans jouer de personnage
    (8, 'lucas_mj', 7, 3, TRUE),
    (9, 'lea93', NULL, 3, FALSE), -- léa assiste sans jouer de personnage
    (10, 'arthur77', NULL, 4, TRUE),
    (11, 'lea93', 2, 4, FALSE),
    (12, 'arthur77', 1, 5, TRUE) ;


SELECT SETVAL('participe_id_participe_seq', COALESCE(MAX(Id_participe), 1)) FROM Participe;
SELECT SETVAL('personnage_id_perso_seq', COALESCE(MAX(Id_perso), 1)) FROM Personnage;
SELECT SETVAL('partie_id_partie_seq', COALESCE(MAX(Id_partie), 1)) FROM Partie;
SELECT SETVAL('salle_id_salle_seq', COALESCE(MAX(Id_salle), 1)) FROM Salle;
SELECT SETVAL('possede_id_possede_seq', COALESCE(MAX(Id_possede), 1)) FROM Possede;
SELECT SETVAL('dispose_id_dispose_seq', COALESCE(MAX(Id_dispose), 1)) FROM dispose;