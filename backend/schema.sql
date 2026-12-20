PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS utilisatrice (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    ecole TEXT NOT NULL,
    promo INTEGER,
    description TEXT,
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
    nb_likes INTEGER NOT NULL DEFAULT 0,
    nb_commentaires INTEGER NOT NULL DEFAULT 0,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (auteur_id) REFERENCES utilisatrice (id) ON DELETE CASCADE
);
