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
