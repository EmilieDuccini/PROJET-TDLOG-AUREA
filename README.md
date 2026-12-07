Architecture globale : 
aurea/
├── README.md
├── .gitignore
├── docs/
│ └── maquettes/
├── frontend/
│ ├── index.html
│ ├── package.json
│ ├── vite.config.js
│ ├── .env
│ ├── public/
│ │ ├── favicon.svg
│ │ └── logo-aurea.svg
│ └── src/
│ ├── main.jsx
│ ├── App.jsx
│ ├── pages/
│ │ ├── Connexion.jsx
│ │ ├── Accueil.jsx
│ │ ├── Profil.jsx
│ │ ├── Rencontres.jsx
│ │ ├── Evenements.jsx
│ │ ├── Contact.jsx
│ │ └── entraide/
│ │ ├── GardeRobe.jsx
│ │ ├── Nourriture.jsx
│ │ ├── ProtectionsHygieniques.jsx
│ │ ├── SortiesSportives.jsx
│ │ └── ObjetsTrouves.jsx
│ ├── components/
│ │ ├── Menu.jsx
│ │ ├── BarreRecherche.jsx
│ │ ├── CartePost.jsx
│ │ ├── CarteEvenement.jsx
│ │ ├── CarteAnnonce.jsx
│ │ └── FormulaireAnnonce.jsx
│ ├── context/
│ │ └── AuthContext.jsx
│ ├── services/
│ │ └── api.js
│ ├── hooks/
│ ├── styles/
│ │ ├── variables.css
│ │ └── global.css
│ └── assets/
└── backend/
├── main.py
├── requirements.txt
├── .env
├── app/
│ ├── config.py
│ ├── database.py
│ ├── security.py
│ ├── models/
│ ├── schemas/
│ ├── routers/
│ │ ├── auth.py
│ │ ├── utilisatrices.py
│ │ ├── posts.py
│ │ ├── evenements.py
│ │ ├── annonces.py
│ │ ├── garde_robe.py
│ │ └── rencontres.py
│ └── services/
├── migrations/
└── tests/

Le dossier aurea/ est le projet entier, celui que tu ouvres dans VS Code (Fichier → Ouvrir un dossier). Le README.md est la page de présentation du projet, en Markdown : à quoi il sert et comment le lancer. C'est aussi ce qu'affiche GitHub en premier. Le .gitignore est un petit fichier texte qui liste ce que Git ne doit jamais sauvegarder ni publier : les dossiers de bibliothèques installées, et surtout les fichiers .env qui contiennent des mots de passe et des clés secrètes. Le dossier docs/ n'a aucun rôle technique : tu y ranges tes maquettes, comme ce PDF, pour les retrouver.

Le frontend

Le dossier frontend/ contient tout ce qui s'exécute dans le navigateur. Le fichier index.html est le point d'entrée : une page quasi vide, avec une simple balise <div id="root"> et un lien vers src/main.jsx. Tout le reste du site est construit dynamiquement par le JavaScript à l'intérieur de cette balise. C'est ce qu'on appelle une single-page application : le navigateur ne recharge pas une nouvelle page à chaque clic, JavaScript remplace simplement le contenu affiché.

Le package.json est la carte d'identité du projet côté JavaScript. Il liste les bibliothèques utilisées (React, React Router pour la navigation entre pages…) et les commandes disponibles, comme npm run dev pour lancer le site en local et npm run build pour produire la version finale. Il lui correspond un dossier node_modules/, qui n'apparaît pas dans mon schéma car il est généré automatiquement. Il contient les centaines de bibliothèques téléchargées, tu n'y touches jamais, et il est exclu par le .gitignore. Le vite.config.js configure Vite, l'outil qui sert ton site pendant le développement et l'assemble au moment de la publication. Tu y toucheras très peu.

Le fichier .env du frontend contient des variables de configuration, typiquement l'adresse du backend (http://localhost:8000 en développement, l'adresse réelle une fois en ligne). Le dossier public/ contient les fichiers copiés tels quels, sans transformation : le favicon (la petite icône dans l'onglet) et ton logo AUREA en SVG, un format vectoriel qui reste net à toutes les tailles.

Tout ton vrai travail se fait dans src/ (pour source) : c'est le code que tu écris, qui sera transformé avant publication. Le fichier main.jsx est le « main » du frontend. Il démarre React et l'accroche à la balise root de index.html. L'extension .jsx désigne du JavaScript dans lequel on peut écrire du HTML directement, ce qui rend les composants beaucoup plus lisibles. Le fichier App.jsx est la racine de l'application : il contient le menu, qui reste visible partout, et la table de routage, c'est-à-dire la correspondance entre une adresse (/profil, /evenements) et la page à afficher.

Le dossier pages/ contient une page par écran de ton menu. En suivant ton croquis, on retrouve Accueil.jsx (le fil des posts et des événements), Profil.jsx, Rencontres.jsx, Evenements.jsx et Contact.jsx, auxquels j'ajoute Connexion.jsx, indispensable puisque chaque femme a un compte. Ta rubrique « Entraide » (garde-robe, nourriture, protections hygiéniques, sorties sportives, objets trouvés) est rangée dans un sous-dossier entraide/ avec un fichier par sous-page.

Le dossier components/ contient les briques réutilisables, par opposition aux pages, qui sont des écrans entiers. Le Menu.jsx est ta barre latérale avec le bouton burger et la croix. La BarreRecherche.jsx est la loupe en haut à droite. La CartePost.jsx affiche un post, et tu l'utilises à l'accueil comme sur un profil. La CarteEvenement.jsx fait de même pour les événements. Les cinq pages d'entraide se ressemblent beaucoup : une liste d'annonces (« j'ai des tampons », « je cherche une robe de gala », « j'ai trouvé un porte-cartes ») et un bouton pour en créer une. Plutôt que de coder cinq fois la même chose, tu écris une seule CarteAnnonce.jsx et un seul FormulaireAnnonce.jsx, et chaque page d'entraide les appelle avec sa catégorie. La garde-robe fait exception parce qu'elle tourne autour des photos et de la notion de prêt, ce qui justifie sa propre logique.

Le dossier context/ gère l'état partagé par toute l'application. AuthContext.jsx retient qui est connectée, pour que n'importe quelle page puisse demander « qui est l'utilisatrice actuelle ? » sans tout repasser de composant en composant. Le dossier services/ contient api.js, le seul endroit du frontend qui parle au backend : il rassemble des fonctions comme recupererPosts() ou creerEvenement(données), qui envoient des requêtes HTTP et reçoivent du JSON. Les pages appellent ces fonctions sans jamais connaître les détails du réseau. Le dossier hooks/ accueille des petites fonctions React réutilisables (par exemple « charger une liste depuis l'API »), vide au début. Le dossier styles/ contient le CSS. Dans variables.css, tu définis une fois pour toutes ta palette (le bordeaux très sombre, le crème, les dorés de ton logo) et tes polices, et tout le reste du site s'y réfère, ce qui te permet de changer l'identité visuelle en un seul endroit. global.css règle les bases communes. Le dossier assets/ accueille les images et illustrations importées directement dans le code.

Le backend

Le dossier backend/ contient le programme Python qui tourne sur un serveur et que le frontend interroge. Le fichier main.py en est le point d'entrée au sens classique : il crée l'application FastAPI, y branche tous les modules et la rend joignable. Tu le lances avec uvicorn main:app --reload. Le requirements.txt est l'équivalent Python du package.json : la liste des bibliothèques à installer avec pip install -r requirements.txt. Le .env du backend contient les secrets (mot de passe de la base de données, clé de chiffrement des sessions) et ne doit jamais être publié.

Dans app/, config.py lit ces variables d'environnement et les met à disposition du reste du code. database.py établit la connexion à la base de données, où seront stockées les comptes, posts, événements et annonces. Pour 10 000 utilisatrices, PostgreSQL est un choix standard et largement suffisant. security.py gère l'authentification : hachage des mots de passe (on ne les stocke jamais en clair) et création des jetons de session, de petits justificatifs signés que le frontend renvoie à chaque requête pour prouver qui il est.

Les trois sous-dossiers suivants fonctionnent ensemble. Dans models/, tu décris la structure des tables de la base en Python : une classe Utilisatrice avec nom, école, promo, email ; une classe Post ; une classe Evenement ; une classe Annonce avec un champ categorie (nourriture, protections hygiéniques, sorties sportives, objets trouvés) ; une classe ArticleGardeRobe avec la photo, le type d'habit et un indicateur « prêtable ». Une bibliothèque appelée ORM (SQLAlchemy) traduit ces classes en vraies tables, ce qui t'évite d'écrire du SQL à la main. Dans schemas/, tu définis ce que l'API accepte en entrée et renvoie en sortie, avec validation automatique (un email doit ressembler à un email, par exemple). On sépare les deux parce que la table contient des champs internes, comme le mot de passe haché, qui ne doivent jamais sortir par l'API. Dans routers/, chaque fichier regroupe les « routes » d'un domaine, c'est-à-dire les adresses que le frontend peut appeler. auth.py gère inscription et connexion, posts.py gère la création et la lecture des posts, et de même pour evenements.py, annonces.py, garde_robe.py et rencontres.py. Le dossier services/ accueille la logique plus complexe qui ne relève pas d'une simple route, comme l'envoi d'emails de confirmation ou le redimensionnement des photos téléversées.

Le dossier migrations/ est géré par l'outil Alembic. Quand tu modifies un modèle (tu ajoutes un champ « taille » aux vêtements), Alembic génère un script qui met à jour la base existante sans perdre les données. Il garde ainsi l'historique de l'évolution de la structure. Enfin, tests/ contient des tests automatiques qui vérifient que ton code fait toujours ce qu'il doit après chaque modification.

Deux points à anticiper

Les photos de garde-robe ne se stockent pas dans la base de données, qui n'est pas faite pour ça. On les place dans un espace de stockage de fichiers (le dossier du serveur au début, puis un service dédié comme Cloudflare R2 ou AWS S3) et la base ne retient que leur adresse. L'autre point est la confiance. Un réseau réservé aux femmes ingénieures qui s'échangent des objets intimes suppose une vérification à l'inscription (email d'école obligatoire, par exemple) et des outils de signalement. Ces briques se prévoient dès le début, car on les ajoute difficilement après coup.

Si tu veux t'épargner l'essentiel du backend, il existe aussi une voie plus rapide : un service comme Supabase fournit directement la base de données, les comptes et le stockage de photos, et tu ne gardes que le frontend. Pour un premier prototype présentable, c'est souvent plus efficace, et tu pourras toujours migrer vers un backend maison plus tard.
