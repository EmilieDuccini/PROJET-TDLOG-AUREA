# Bibliothèque de test

Dix profils complets et inventés pour essayer toutes les fonctionnalités d'AURÉA.
Rien dans le site ne dépend de ce dossier.

## Les commandes

À lancer depuis `backend/` :

| Commande | Effet |
| --- | --- |
| `.venv/bin/python -m demo ajouter` | Ajoute les dix profils. Ne fait rien s'ils sont déjà là. |
| `.venv/bin/python -m demo photos` | Complète les photos des profils déjà là avec des images blanches, sans toucher au reste. |
| `.venv/bin/python -m demo reinitialiser` | Les remet comme au début. Tout ce qui a été fait avec eux est perdu. |
| `.venv/bin/python -m demo supprimer` | Les enlève de la base, avec leurs publications, photos, likes et amitiés. |

Les autres comptes ne sont pas touchés. Leurs likes et commentaires sur les publications de test partent avec elles.

**Pour s'en débarrasser pour de bon :** lancer `supprimer`, puis effacer le dossier `backend/demo/`.
Le fichier `backend/tests/test_demo.py` est alors ignoré, on peut l'effacer aussi.

## Se connecter

L'adresse est `prénom@demo.example` (pour Lina, c'est `ines@demo.example`).
Le mot de passe est le même pour les dix : `aurea1234`.

Pour garder deux comptes ouverts en même temps, ouvre le site sous deux adresses différentes, par exemple
`http://localhost:5050` et `http://fatou.localhost:5050` (Chrome, Edge et Firefox).

## Qui est qui, vu par Fatou

| Profil | Lien avec Fatou | Ce que le profil contient | Ce que Fatou doit voir |
| --- | --- | --- | --- |
| Jeanne | amie | tout public | tout, sans aucun cadenas |
| Aminata | amie | tout public | tout, sans aucun cadenas |
| Priya | amie | public et réservé | tout, avec un cadenas sur 1 publication et 1 jupe |
| Lina | amie | public et réservé | tout, avec un cadenas sur 1 publication et 1 combinaison |
| Elena | demande envoyée | tout public | tout |
| Nour | aucun | tout public | tout, même le téléphone |
| Mei | aucun | public et réservé | 3 publications sur 4, 1 vêtement sur 2, mail caché |
| Alice | aucun | public et réservé | 3 publications sur 4, 1 vêtement sur 2, téléphone caché |
| Lucie | elle a demandé Fatou | public et réservé | 3 publications sur 4, 1 vêtement sur 2, téléphone caché |

Fatou a elle-même une publication (« Mon stage est validé ») et une robe rouge réservées à ses amies.

## À tester

**Visibilité, avec Fatou**
- [ ] Ouvrir les neuf profils et comparer avec le tableau.
- [ ] Accepter Lucie (« Moi aussi ») : sa 4e publication, son téléphone et son blazer apparaissent.
- [ ] Accueil : cocher « Seulement mes amies », il ne reste que ses amies.
- [ ] Événements, onglet « Mes amies y vont » : 6 événements, avec le prénom des amies sur chaque carte.
- [ ] Rechercher « nuit » : « Paris la nuit » de Lina sort (amie), « Mon assistant de nuit » de Mei ne sort pas.
- [ ] Retirer Priya : sa publication et sa jupe réservées disparaissent.
- [ ] Publier pour « Mes amies », puis vérifier avec Jeanne (la voit) et Mei (ne la voit pas).
- [ ] Mon profil : ajouter un contact, changer qui le voit, le retirer.

**Le reste du site**
- [ ] Aimer, commenter, enregistrer, signaler une publication, supprimer la sienne.
- [ ] Enregistrer une publication (marque-page), puis la retrouver dans Mon profil, onglet « Enregistrées ».
- [ ] Publier un texte, une photo, un événement, une demande d'entraide, et anonymement.
- [ ] Rencontres : passer un profil, demander une amie, annuler, revoir les profils passés.
- [ ] Événements : cliquer sur « Je suis intéressée ». Entraide : proposer son aide.
- [ ] Garde-robe : ouvrir l'armoire, emprunter un vêtement, accepter avec l'autre compte.
- [ ] Profil : changer la photo, la description, les photos descriptives, les intérêts.
- [ ] Mettre quelqu'un en sourdine, essayer le mode lilas, regarder le site sur téléphone.
