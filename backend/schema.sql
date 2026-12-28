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
    prive INTEGER NOT NULL DEFAULT 0 CHECK (prive IN (0, 1)),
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
CREATE TABLE IF NOT EXISTS commentaire (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    auteur_id INTEGER NOT NULL,
    contenu TEXT NOT NULL,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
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
    FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS aide (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    aidante_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    vue INTEGER NOT NULL DEFAULT 0,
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
