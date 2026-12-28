const fil = document.getElementById("fil");
const etat = document.getElementById("etat-fil");

let curseur = null;
let enChargement = false;
let termine = false;
let version = 0;
let adresseFil = fil.dataset.api || adresseApi;

const filtreAmies = document.getElementById("filtre-amies");

// Le choix dure le temps de la visite : à la suivante, on retrouve tout le monde.
if (filtreAmies) {
  filtreAmies.checked = sessionStorage.getItem("fil-amies") === "oui";
  if (filtreAmies.checked) {
    adresseFil = filtreAmies.dataset.api;
  }
  filtreAmies.addEventListener("change", () => {
    sessionStorage.setItem("fil-amies", filtreAmies.checked ? "oui" : "non");
    changerFil(filtreAmies.checked ? filtreAmies.dataset.api : adresseApi);
  });
}

function afficherFinDuFil() {
  const vide = !fil.children.length;
  if (filtreAmies && filtreAmies.checked) {
    const lien = creer("a", "bouton-discret", "Rencontrer de nouvelles amies");
    lien.href = "/rencontres";
    etat.replaceChildren(
      creer("p", "", vide ? "Rien pour l'instant du côté de tes amies." : "Tu as tout vu chez tes amies."),
      lien
    );
    return;
  }
  etat.textContent = vide ? (fil.dataset.vide || "Rien à afficher pour l'instant.") : "Tu as tout vu pour le moment.";
}

async function chargerPlus() {
  if (enChargement || termine) {
    return;
  }
  enChargement = true;
  const maVersion = version;
  const squelettes = curseur === null ? [carteSquelette(), carteSquelette()] : [];
  squelettes.forEach((carteVide) => fil.appendChild(carteVide));
  etat.textContent = curseur === null ? "" : "Chargement des publications…";
  try {
    const liaison = adresseFil.includes("?") ? "&" : "?";
    const donnees = await appeler(curseur === null ? adresseFil : `${adresseFil}${liaison}avant=${curseur}`);
    if (maVersion !== version) {
      return;
    }
    squelettes.forEach((carteVide) => carteVide.remove());
    donnees.posts.forEach((post) => fil.appendChild(carte(post, remplirSiCourt)));
    curseur = donnees.suivant;
    termine = donnees.suivant === null;
    etat.textContent = "";
    if (termine) {
      afficherFinDuFil();
    }
    enChargement = false;
    remplirSiCourt();
  } catch (erreur) {
    squelettes.forEach((carteVide) => carteVide.remove());
    etat.textContent = "Impossible de charger les publications. Réessaie en défilant.";
  } finally {
    if (maVersion === version) {
      enChargement = false;
    }
  }
}

function changerFil(adresse) {
  version += 1;
  adresseFil = adresse;
  curseur = null;
  enChargement = false;
  termine = false;
  fil.replaceChildren();
  chargerPlus();
}

const messageVide = fil.dataset.vide;

document.querySelectorAll("[data-fil]").forEach((filtre) => {
  filtre.addEventListener("click", () => {
    document.querySelectorAll("[data-fil]").forEach((autre) => {
      autre.classList.toggle("active", autre === filtre);
      autre.setAttribute("aria-pressed", String(autre === filtre));
    });
    fil.dataset.vide = filtre.dataset.vide || messageVide;
    changerFil(filtre.dataset.fil);
  });
});

function remplirSiCourt() {
  if (!termine && document.documentElement.scrollHeight <= window.innerHeight + 200) {
    chargerPlus();
  }
}

window.addEventListener("scroll", () => {
  const bas = window.innerHeight + window.scrollY;
  if (bas > document.documentElement.scrollHeight - 400) {
    chargerPlus();
  }
});

chargerPlus();
