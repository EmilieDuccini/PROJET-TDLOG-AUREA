const fil = document.getElementById("fil");
const etat = document.getElementById("etat-fil");

let curseur = null;
let enChargement = false;
let termine = false;

async function chargerPlus() {
  if (enChargement || termine) {
    return;
  }
  enChargement = true;
  etat.textContent = "Chargement des publications…";
  try {
    const adresse = curseur === null ? adresseApi : `${adresseApi}?avant=${curseur}`;
    const reponse = await fetch(adresse, { headers: { Accept: "application/json" } });
    if (reponse.status === 401) {
      window.location.href = "/connexion";
      return;
    }
    if (!reponse.ok) {
      throw new Error(`Erreur ${reponse.status}`);
    }
    const donnees = await reponse.json();
    donnees.posts.forEach((post) => fil.appendChild(carte(post, remplirSiCourt)));
    curseur = donnees.suivant;
    termine = donnees.suivant === null;
    etat.textContent = termine ? "Vous avez tout vu pour le moment." : "";
    enChargement = false;
    remplirSiCourt();
  } catch (erreur) {
    etat.textContent = "Impossible de charger les publications. Réessayez en défilant.";
  } finally {
    enChargement = false;
  }
}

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
