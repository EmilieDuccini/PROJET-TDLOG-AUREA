const champRecherche = document.getElementById("champ-recherche");
const resultats = document.getElementById("resultats");
const accueilRecherche = document.getElementById("accueil-recherche");
const puces = document.querySelectorAll("[data-genre]");

// Vide depuis l'onglet Recherche ; sinon l'onglet d'où l'on vient, et on n'en sort pas.
const cible = document.getElementById("formulaire-recherche").dataset.cible;

let genre = cible;
let numero = 0;
let delai = null;

function resultatProfil(profil) {
  const lien = lienProfil(profil, "resultat-profil");
  const avatar = creer("span", "avatar", profil.photo_profil ? "" : profil.initiales);
  if (profil.photo_profil) {
    const image = creer("img");
    image.src = profil.photo_profil;
    image.alt = "";
    avatar.appendChild(image);
  }
  lien.append(avatar, creer("b", "", profil.auteur), creer("span", "meta", profil.ecole));
  return lien;
}

function resultatPost(donnees) {
  const lien = creer("a", "resultat-post");
  lien.href = donnees.adresse;
  const vignette = creer("span", "resultat-vignette");
  if (donnees.photos.length) {
    const image = creer("img");
    image.src = donnees.photos[0];
    image.alt = "";
    vignette.appendChild(image);
  } else {
    vignette.appendChild(icone({ evenement: "calendar-event", entraide: "heart-handshake" }[donnees.type] || "message"));
  }
  const bloc = donnees.evenement || donnees.entraide;
  const texte = creer("span", "resultat-texte");
  let detail = depuis(donnees.date);
  if (donnees.evenement) {
    const quand = new Date(donnees.evenement.date.replace(" ", "T"));
    detail = `${quand.toLocaleDateString("fr-FR", { day: "numeric", month: "long" })} · ${donnees.evenement.lieu}`;
  }
  texte.append(
    creer("b", "", bloc ? bloc.titre : donnees.contenu || "Photo"),
    creer("span", "meta", `${donnees.auteur} · ${detail}`)
  );
  lien.append(vignette, texte);
  return lien;
}

const SECTIONS = [
  ["profils", "Profils", "resultats-profils", resultatProfil],
  ["vetements", "Garde-robe", "grille-vetements", carteVetement],
  ["evenements", "Événements", "resultats-posts", resultatPost],
  ["entraide", "Entraide", "resultats-posts", resultatPost],
  ["publications", "Publications", "resultats-posts", resultatPost],
];

function section([nom, titre, classe, construire], elements) {
  const bloc = creer("section", "resultats-section");
  const liste = creer("div", classe);
  liste.append(...elements.map(construire));
  if (cible) {
    bloc.appendChild(liste);
    return bloc;
  }
  const entete = creer("div", "resultats-entete");
  entete.appendChild(creer("h2", "", titre));
  if (!genre && elements.length >= 6) {
    const voir = creer("button", "bouton-discret", "Tout voir");
    voir.type = "button";
    voir.addEventListener("click", () => choisirGenre(nom));
    entete.appendChild(voir);
  }
  bloc.append(entete, liste);
  return bloc;
}

async function chercher() {
  const texte = champRecherche.value.trim();
  const adresse = new URLSearchParams();
  if (cible) {
    adresse.set("genre", cible);
  }
  if (texte) {
    adresse.set("q", texte);
  }
  const criteres = adresse.toString();
  window.history.replaceState(null, "", criteres ? `?${criteres}` : window.location.pathname);
  numero += 1;
  const monNumero = numero;
  accueilRecherche.hidden = Boolean(texte);
  if (!texte) {
    resultats.replaceChildren();
    return;
  }
  try {
    const parametres = new URLSearchParams({ q: texte });
    if (genre) {
      parametres.set("genre", genre);
    }
    const donnees = await appeler(`/api/recherche?${parametres}`);
    if (monNumero !== numero) {
      return;
    }
    const sections = SECTIONS.filter(([nom]) => donnees[nom].length).map((infos) => section(infos, donnees[infos[0]]));
    resultats.replaceChildren(...sections);
    if (!sections.length) {
      resultats.appendChild(creer("p", "etat-fil", `Rien trouvé pour « ${texte} ».`));
    }
  } catch (erreur) {
    resultats.replaceChildren(creer("p", "etat-fil", erreur.message));
  }
}

function choisirGenre(nouveau) {
  genre = nouveau;
  puces.forEach((puce) => {
    const active = puce.dataset.genre === genre;
    puce.classList.toggle("active", active);
    puce.setAttribute("aria-pressed", String(active));
  });
  chercher();
}

puces.forEach((puce) => puce.addEventListener("click", () => choisirGenre(puce.dataset.genre)));

champRecherche.addEventListener("input", () => {
  window.clearTimeout(delai);
  delai = window.setTimeout(chercher, 250);
});

document.querySelectorAll("[data-idee]").forEach((idee) => {
  idee.addEventListener("click", () => {
    champRecherche.value = idee.dataset.idee;
    chercher();
  });
});

document.getElementById("formulaire-recherche").addEventListener("submit", (evenement) => {
  evenement.preventDefault();
  chercher();
});

champRecherche.value = new URLSearchParams(window.location.search).get("q") || "";
chercher();
