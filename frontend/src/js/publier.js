const formulaire = document.getElementById("formulaire-publication");
const envoyer = document.getElementById("envoyer");
const etat = document.getElementById("etat");
const choix = document.getElementById("photo");
const apercu = document.getElementById("apercu");
const vide = document.getElementById("photo-vide");
const retirer = document.getElementById("retirer-photo");
const zone = document.getElementById("zone-photo");
const texte = document.getElementById("contenu");
const compteur = document.getElementById("compteur");
const anonyme = document.getElementById("anonyme");
const suggestions = document.getElementById("suggestions");

let photo = null;
let adressePhoto = null;
const mentionnees = new Map();

function actualiser() {
  compteur.textContent = String(texte.value.length);
  const complet = [...formulaire.querySelectorAll("[required]")].every((champ) => champ.value.trim());
  const rempli = formulaire.dataset.type !== "classique" || texte.value.trim() || photo;
  const illustre = formulaire.dataset.type !== "vetement" || photo;
  envoyer.disabled = !(complet && rempli && illustre);
}

function afficherPhoto(blob) {
  if (adressePhoto) {
    URL.revokeObjectURL(adressePhoto);
  }
  photo = blob;
  adressePhoto = blob ? URL.createObjectURL(blob) : null;
  apercu.hidden = !blob;
  retirer.hidden = !blob;
  vide.hidden = Boolean(blob);
  zone.classList.toggle("avec-photo", Boolean(blob));
  if (blob) {
    apercu.src = adressePhoto;
  }
  actualiser();
}

choix.addEventListener("change", async () => {
  if (!choix.files.length) {
    return;
  }
  etat.textContent = "";
  try {
    afficherPhoto(await reduirePhoto(choix.files[0]));
  } catch (erreur) {
    etat.textContent = "Ce fichier n'est pas une image lisible. Essaie en JPEG ou PNG.";
  }
  choix.value = "";
});

retirer.addEventListener("click", (evenement) => {
  evenement.preventDefault();
  afficherPhoto(null);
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
  if (photo) {
    corps.append("photo", photo, "photo.jpg");
  }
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
