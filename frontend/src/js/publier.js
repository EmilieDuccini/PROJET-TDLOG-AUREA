const formulaire = document.getElementById("formulaire-publication");
const envoyer = document.getElementById("envoyer");
const etat = document.getElementById("etat");
const choix = document.getElementById("photo");
const zone = document.getElementById("zone-photo");
const libelle = document.getElementById("photo-libelle");
const listePhotos = document.getElementById("photos-choisies");
const notePhotos = document.getElementById("note-photos");
const texte = document.getElementById("contenu");
const compteur = document.getElementById("compteur");
const anonyme = document.getElementById("anonyme");
const suggestions = document.getElementById("suggestions");

// Un vêtement n'a qu'une photo : son champ n'a pas l'attribut multiple.
const photosMax = choix.multiple ? Number(choix.dataset.max) : 1;
const libelleDepart = libelle.textContent;
const zonePetite = zone.classList.contains("petite");
let photos = [];
let preparation = false;
const mentionnees = new Map();

function actualiser() {
  compteur.textContent = String(texte.value.length);
  const complet = [...formulaire.querySelectorAll("[required]")].every((champ) => champ.value.trim());
  const rempli = formulaire.dataset.type !== "classique" || texte.value.trim() || photos.length;
  const illustre = formulaire.dataset.type !== "vetement" || photos.length;
  envoyer.disabled = preparation || !(complet && rempli && illustre);
}

function vignette(photo, rang) {
  const element = creer("li");
  const premiere = creer("button", "photo-choisie");
  premiere.type = "button";
  premiere.disabled = rang === 0;
  premiere.setAttribute("aria-label", rang === 0 ? "Photo de couverture" : `Mettre la photo ${rang + 1} en premier`);
  const image = creer("img");
  image.src = photo.adresse;
  image.alt = "";
  premiere.appendChild(image);
  premiere.addEventListener("click", () => {
    afficherPhotos([photo, ...photos.filter((autre) => autre !== photo)]);
    listePhotos.scrollTo({ left: 0 });
  });
  const retirer = bouton("publier-retirer", `Retirer la photo ${rang + 1}`, "x");
  retirer.addEventListener("click", () => {
    URL.revokeObjectURL(photo.adresse);
    afficherPhotos(photos.filter((autre) => autre !== photo));
  });
  element.append(premiere, retirer);
  if (rang === 0 && photos.length > 1) {
    element.appendChild(creer("span", "photo-couverture", "Couverture"));
  }
  return element;
}

function afficherPhotos(nouvelles) {
  photos = nouvelles;
  listePhotos.replaceChildren(...photos.map(vignette));
  listePhotos.hidden = !photos.length;
  zone.hidden = photos.length >= photosMax;
  zone.classList.toggle("petite", zonePetite || photos.length > 0);
  libelle.textContent = photos.length ? `Ajouter d'autres photos (${photos.length} sur ${photosMax})` : libelleDepart;
  if (notePhotos) {
    notePhotos.hidden = photos.length < 2;
  }
  actualiser();
}

choix.addEventListener("change", async () => {
  const fichiers = [...choix.files];
  choix.value = "";
  if (!fichiers.length) {
    return;
  }
  const places = photosMax - photos.length;
  const messages = [];
  if (fichiers.length > places) {
    messages.push(`${photosMax} photos maximum : les dernières n'ont pas été ajoutées.`);
  }
  preparation = true;
  actualiser();
  etat.textContent = "Préparation des photos…";
  const pretes = [];
  // Une par une : réduire dix grandes photos à la fois peut saturer un téléphone.
  for (const fichier of fichiers.slice(0, places)) {
    try {
      const image = await reduirePhoto(fichier);
      pretes.push({ image, adresse: URL.createObjectURL(image) });
    } catch (erreur) {
      messages.push(`« ${fichier.name} » n'est pas une image lisible. Essaie en JPEG ou PNG.`);
    }
  }
  preparation = false;
  etat.textContent = messages.join(" ");
  afficherPhotos([...photos, ...pretes]);
});

formulaire.addEventListener("input", actualiser);

function debutMention() {
  const avant = texte.value.slice(0, texte.selectionStart);
  const trouve = avant.match(/(?:^|\s)@([^\s@]*(?: [^\s@]+)?)$/);
  return trouve ? { debut: avant.length - trouve[1].length - 1, mot: trouve[1] } : null;
}

function masquerSuggestions() {
  suggestions.replaceChildren();
  suggestions.hidden = true;
}

let recherche = 0;

async function proposerMentions() {
  recherche += 1;
  const maRecherche = recherche;
  const mention = debutMention();
  if (!mention || !mention.mot || (anonyme && anonyme.checked)) {
    masquerSuggestions();
    return;
  }
  const { utilisatrices } = await appeler(`/api/utilisatrices?q=${encodeURIComponent(mention.mot)}`)
    .catch(() => ({ utilisatrices: [] }));
  if (maRecherche !== recherche) {
    return;
  }
  suggestions.replaceChildren(...utilisatrices.map((profil) => {
    const option = creer("button", "suggestion");
    option.type = "button";
    option.append(creer("b", "", profil.auteur), creer("span", "meta", profil.ecole));
    option.addEventListener("click", () => {
      const fin = texte.selectionStart;
      texte.setRangeText(`@${profil.auteur} `, mention.debut, fin, "end");
      mentionnees.set(profil.id, profil.auteur);
      masquerSuggestions();
      texte.focus();
      actualiser();
    });
    return option;
  }));
  suggestions.hidden = !utilisatrices.length;
}

if (suggestions) {
  texte.addEventListener("input", proposerMentions);
}

if (anonyme && suggestions) {
  anonyme.addEventListener("change", () => {
    masquerSuggestions();
    document.getElementById("note-anonyme").hidden = !anonyme.checked;
    const choixVisibilite = document.getElementById("choix-visibilite");
    if (choixVisibilite) {
      choixVisibilite.hidden = anonyme.checked;
      choixVisibilite.disabled = anonyme.checked;
    }
  });
}

formulaire.addEventListener("submit", (evenement) => evenement.preventDefault());

envoyer.addEventListener("click", async () => {
  envoyer.disabled = true;
  etat.textContent = "Publication en cours…";
  const corps = new FormData(formulaire);
  corps.delete("photo");
  photos.forEach(({ image }) => corps.append("photo", image, "photo.jpg"));
  corps.set("mentions", [...mentionnees.keys()].join(","));
  try {
    const reponse = await appeler(formulaire.dataset.adresse, { method: "POST", body: corps });
    window.location.href = reponse.adresse || formulaire.dataset.retour;
  } catch (erreur) {
    etat.textContent = erreur.message;
    actualiser();
  }
});

actualiser();
