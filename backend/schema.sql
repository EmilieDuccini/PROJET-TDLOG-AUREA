PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS utilisatrice (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    ecole TEXT NOT NULL,
    promo INTEGER,
    description TEXT,
    photo TEXT,
    telephone TEXT,
    officielle INTEGER NOT NULL DEFAULT 0 CHECK (officielle IN (0, 1)),
    photos_proposees INTEGER NOT NULL DEFAULT 0 CHECK (photos_proposees IN (0, 1)),
    email TEXT NOT NULL UNIQUE,
    mot_de_passe_hache TEXT NOT NULL,
    date_creation TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS post (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    auteur_id INTEGER NOT NULL,
    contenu TEXT NOT NULL,
    avec_photo INTEGER NOT NULL DEFAULT 0 CHECK (avec_photo IN (0, 1)),
    couleur_photo TEXT,
    photo TEXT,
    type TEXT NOT NULL DEFAULT 'classique' CHECK (type IN ('classique', 'evenement', 'entraide')),
    anonyme INTEGER NOT NULL DEFAULT 0 CHECK (anonyme IN (0, 1)),
    visibilite TEXT NOT NULL DEFAULT 'toutes' CHECK (visibilite IN ('toutes', 'amies')),
    nb_likes INTEGER NOT NULL DEFAULT 0,
    nb_commentaires INTEGER NOT NULL DEFAULT 0,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (auteur_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

-- Les photos d'une publication à partir de la deuxième, dans l'ordre où elles défilent.
-- La première reste dans post.photo : c'est la couverture, montrée seule dans les grilles.
CREATE TABLE IF NOT EXISTS photo_post (
    post_id INTEGER NOT NULL,
    rang INTEGER NOT NULL CHECK (rang >= 2),
    fichier TEXT NOT NULL,
    PRIMARY KEY (post_id, rang),
    FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE
);

-- Un like = une ligne. La clé primaire empêche d'aimer deux fois la même publication.
-- post.nb_likes ne contient que les likes fictifs de seed.py ; ils s'ajoutent à ceux d'ici.
CREATE TABLE IF NOT EXISTS aime (
    post_id INTEGER NOT NULL,
    utilisatrice_id INTEGER NOT NULL,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (post_id, utilisatrice_id),
    FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE,
    FOREIGN KEY (utilisatrice_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

-- Le nombre affiché est compté ici ; post.nb_commentaires (chiffre fictif de seed.py) n'est plus lu.
-- Les réponses n'ont qu'un niveau. parent_id : le commentaire sous lequel une réponse est rangée.
-- reponse_a_id : la personne citée avec un « @ », seulement quand on répond à une réponse.
CREATE TABLE IF NOT EXISTS commentaire (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    auteur_id INTEGER NOT NULL,
    contenu TEXT NOT NULL,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    parent_id INTEGER REFERENCES commentaire (id) ON DELETE CASCADE,
    reponse_a_id INTEGER REFERENCES utilisatrice (id) ON DELETE SET NULL,
    FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE,
    FOREIGN KEY (auteur_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS index_commentaire_post ON commentaire (post_id);

CREATE TABLE IF NOT EXISTS sauvegarde (
    post_id INTEGER NOT NULL,
    utilisatrice_id INTEGER NOT NULL,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (post_id, utilisatrice_id),
    FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE,
    FOREIGN KEY (utilisatrice_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS signalement (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    signaleuse_id INTEGER NOT NULL,
    motif TEXT NOT NULL,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (post_id, signaleuse_id),
    FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE,
    FOREIGN KEY (signaleuse_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sourdine (
    utilisatrice_id INTEGER NOT NULL,
    masquee_id INTEGER NOT NULL,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (utilisatrice_id, masquee_id),
    CHECK (utilisatrice_id <> masquee_id),
    FOREIGN KEY (utilisatrice_id) REFERENCES utilisatrice (id) ON DELETE CASCADE,
    FOREIGN KEY (masquee_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mention (
    post_id INTEGER NOT NULL,
    utilisatrice_id INTEGER NOT NULL,
    PRIMARY KEY (post_id, utilisatrice_id),
    FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE,
    FOREIGN KEY (utilisatrice_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS evenement (
    post_id INTEGER PRIMARY KEY,
    titre TEXT NOT NULL,
    lieu TEXT NOT NULL,
    date_evenement TEXT NOT NULL,
    officiel INTEGER NOT NULL DEFAULT 0 CHECK (officiel IN (0, 1)),
    organisateur TEXT,
    avec_bouton INTEGER NOT NULL DEFAULT 1 CHECK (avec_bouton IN (0, 1)),
    FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS participation (
    post_id INTEGER NOT NULL,
    utilisatrice_id INTEGER NOT NULL,
    seule INTEGER NOT NULL DEFAULT 0 CHECK (seule IN (0, 1)),
    PRIMARY KEY (post_id, utilisatrice_id),
    FOREIGN KEY (post_id) REFERENCES evenement (post_id) ON DELETE CASCADE,
    FOREIGN KEY (utilisatrice_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS entraide (
    post_id INTEGER PRIMARY KEY,
    titre TEXT NOT NULL,
    lieu TEXT,
    date_besoin TEXT,
    besoin TEXT,
    resolue INTEGER NOT NULL DEFAULT 0 CHECK (resolue IN (0, 1)),
    contact_type TEXT,
    contact_valeur TEXT,
    FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS aide (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    aidante_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    vue INTEGER NOT NULL DEFAULT 0,
    contact_type TEXT,
    contact_valeur TEXT,
    acceptee INTEGER NOT NULL DEFAULT 0 CHECK (acceptee IN (0, 1)),
    reponse_type TEXT,
    reponse_valeur TEXT,
    vue_aidante INTEGER NOT NULL DEFAULT 1,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (post_id, aidante_id),
    FOREIGN KEY (post_id) REFERENCES entraide (post_id) ON DELETE CASCADE,
    FOREIGN KEY (aidante_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS vetement (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proprietaire_id INTEGER NOT NULL,
    titre TEXT NOT NULL,
    description TEXT,
    categorie TEXT NOT NULL,
    taille TEXT NOT NULL,
    lieu TEXT NOT NULL,
    mode TEXT NOT NULL CHECK (mode IN ('pret', 'don')),
    photo TEXT,
    disponible INTEGER NOT NULL DEFAULT 1 CHECK (disponible IN (0, 1)),
    visibilite TEXT NOT NULL DEFAULT 'toutes' CHECK (visibilite IN ('toutes', 'amies')),
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (proprietaire_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS demande (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vetement_id INTEGER NOT NULL,
    demandeuse_id INTEGER NOT NULL,
    date_souhaitee TEXT,
    message TEXT,
    statut TEXT NOT NULL DEFAULT 'en_attente'
        CHECK (statut IN ('en_attente', 'acceptee', 'refusee', 'annulee', 'terminee')),
    vue_proprietaire INTEGER NOT NULL DEFAULT 0,
    vue_demandeuse INTEGER NOT NULL DEFAULT 1,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (vetement_id) REFERENCES vetement (id) ON DELETE CASCADE,
    FOREIGN KEY (demandeuse_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS index_vetement_categorie ON vetement (categorie);
CREATE INDEX IF NOT EXISTS index_demande_vetement ON demande (vetement_id);

CREATE TABLE IF NOT EXISTS interet (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    categorie TEXT NOT NULL,
    nom TEXT NOT NULL,
    cle TEXT NOT NULL,
    propose INTEGER NOT NULL DEFAULT 0 CHECK (propose IN (0, 1)),
    UNIQUE (categorie, cle)
);

CREATE TABLE IF NOT EXISTS gout (
    utilisatrice_id INTEGER NOT NULL,
    interet_id INTEGER NOT NULL,
    PRIMARY KEY (utilisatrice_id, interet_id),
    FOREIGN KEY (utilisatrice_id) REFERENCES utilisatrice (id) ON DELETE CASCADE,
    FOREIGN KEY (interet_id) REFERENCES interet (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS question_vue (
    utilisatrice_id INTEGER NOT NULL,
    categorie TEXT NOT NULL,
    importance INTEGER CHECK (importance BETWEEN 1 AND 10),
    PRIMARY KEY (utilisatrice_id, categorie),
    FOREIGN KEY (utilisatrice_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS index_gout_interet ON gout (interet_id);

CREATE TABLE IF NOT EXISTS contact (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisatrice_id INTEGER NOT NULL,
    type TEXT NOT NULL,
    valeur TEXT NOT NULL,
    visibilite TEXT NOT NULL DEFAULT 'toutes' CHECK (visibilite IN ('toutes', 'amies')),
    UNIQUE (utilisatrice_id, type, valeur),
    FOREIGN KEY (utilisatrice_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS photo_profil (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisatrice_id INTEGER NOT NULL,
    fichier TEXT NOT NULL,
    legende TEXT,
    type TEXT,
    FOREIGN KEY (utilisatrice_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS rencontre (
    auteur_id INTEGER NOT NULL,
    cible_id INTEGER NOT NULL,
    choix TEXT NOT NULL CHECK (choix IN ('amie', 'passer')),
    vue INTEGER NOT NULL DEFAULT 0 CHECK (vue IN (0, 1)),
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (auteur_id, cible_id),
    CHECK (auteur_id <> cible_id),
    FOREIGN KEY (auteur_id) REFERENCES utilisatrice (id) ON DELETE CASCADE,
    FOREIGN KEY (cible_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS index_photo_profil ON photo_profil (utilisatrice_id);
CREATE INDEX IF NOT EXISTS index_rencontre_cible ON rencontre (cible_id);

CREATE TABLE IF NOT EXISTS verification (
    email TEXT NOT NULL,
    usage TEXT NOT NULL CHECK (usage IN ('inscription', 'mot_de_passe')),
    code_hache TEXT NOT NULL,
    essais INTEGER NOT NULL DEFAULT 0,
    envoye_le TEXT NOT NULL,
    nom TEXT,
    ecole TEXT,
    mot_de_passe_hache TEXT,
    PRIMARY KEY (email, usage)
);
