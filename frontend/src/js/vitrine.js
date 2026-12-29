const vitrine = document.getElementById("vitrine");
const etatVitrine = document.getElementById("etat-vitrine");
const formulaireFiltres = document.getElementById("filtres");

let suivant = null;
let occupee = false;
let finie = false;
let tour = 0;

function criteres() {
  const valeurs = new URLSearchParams();
  new FormData(formulaireFiltres).forEach((valeur, nom) => {
    if (valeur.trim()) {
      valeurs.set(nom, valeur.trim());
    }
  });
  return valeurs;
}

async function chargerVitrine() {
  if (occupee || finie) {
    return;
  }
  occupee = true;
  const monTour = tour;
  const parametres = criteres();
  if (suivant !== null) {
    parametres.set("avant", suivant);
  }
  try {
    const donnees = await appeler(`/api/vetements?${parametres}`);
    if (monTour !== tour) {
      return;
    }
    vitrine.append(...donnees.vetements.map(carteVetement));
    suivant = donnees.suivant;
    finie = suivant === null;
    const messageVide = criteres().toString()
      ? "Aucun vêtement ne correspond. Essaie d'enlever un filtre."
      : "Rien à emprunter pour l'instant. Repasse bientôt !";
    etatVitrine.textContent = vitrine.children.length ? "" : messageVide;
    occupee = false;
    if (!finie && document.documentElement.scrollHeight <= window.innerHeight + 300) {
      chargerVitrine();
    }
  } catch (erreur) {
    if (monTour === tour) {
      etatVitrine.textContent = erreur.message;
      occupee = false;
    }
  }
}

function relancer() {
  tour += 1;
  suivant = null;
  occupee = false;
  finie = false;
  vitrine.replaceChildren();
  const parametres = criteres().toString();
  window.history.replaceState(null, "", parametres ? `?${parametres}` : window.location.pathname);
  chargerVitrine();
}

const initiaux = new URLSearchParams(window.location.search);
initiaux.forEach((valeur, nom) => {
  const champ = formulaireFiltres.elements[nom];
  if (champ) {
    champ.value = valeur;
  }
});
if (["taille", "mode", "lieu"].some((nom) => initiaux.get(nom))) {
  document.getElementById("plus-filtres").open = true;
}

let attente = null;
formulaireFiltres.addEventListener("input", (evenement) => {
  window.clearTimeout(attente);
  attente = window.setTimeout(relancer, evenement.target.tagName === "SELECT" ? 0 : 300);
});
formulaireFiltres.addEventListener("submit", (evenement) => {
  evenement.preventDefault();
  relancer();
});

window.addEventListener("scroll", () => {
  if (window.innerHeight + window.scrollY > document.documentElement.scrollHeight - 500) {
    chargerVitrine();
  }
});

chargerVitrine();

// On arrive par la loupe d'une page Garde-robe : prête à écrire.
if (window.location.hash === "#chercher") {
  formulaireFiltres.elements.q.focus();
}
