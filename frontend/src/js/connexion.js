const formulaire = document.getElementById("formulaire");
const modeInscription = formulaire.dataset.mode === "signup";
const champMotDePasse = document.getElementById("mot_de_passe");
const boutonOeil = document.getElementById("oeil");
const listeEcoles = document.getElementById("ecole");

function emailValide(valeur) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(valeur);
}

function effacerErreurs() {
  document.querySelectorAll(".message-champ").forEach((message) => {
    message.textContent = "";
  });
  document.querySelectorAll(".saisie").forEach((boite) => {
    boite.classList.remove("erreur");
  });
  document.querySelector(".message-general").textContent = "";
}

function afficherErreur(idChamp, texte) {
  document.querySelector(`.message-champ[data-pour="${idChamp}"]`).textContent = texte;
  document.getElementById(idChamp).closest(".saisie").classList.add("erreur");
}

function griserListeVide() {
  listeEcoles.classList.toggle("vide", listeEcoles.value === "");
}

boutonOeil.addEventListener("click", () => {
  const masque = champMotDePasse.type === "password";
  champMotDePasse.type = masque ? "text" : "password";
  boutonOeil.innerHTML = masque
    ? '<i class="ti ti-eye-off"></i>'
    : '<i class="ti ti-eye"></i>';
  boutonOeil.setAttribute(
    "aria-label",
    masque ? "Masquer le mot de passe" : "Afficher le mot de passe"
  );
});

if (listeEcoles) {
  griserListeVide();
  listeEcoles.addEventListener("change", griserListeVide);
}

formulaire.addEventListener("submit", (evenement) => {
  effacerErreurs();
  let valide = true;

  if (modeInscription) {
    if (document.getElementById("nom").value.trim().length < 2) {
      afficherErreur("nom", "Entrez votre prénom et votre nom");
      valide = false;
    }
    if (listeEcoles.value === "") {
      afficherErreur("ecole", "Choisissez votre école");
      valide = false;
    }
  }

  if (!emailValide(document.getElementById("email").value.trim())) {
    afficherErreur("email", "Cette adresse email ne semble pas valide");
    valide = false;
  }

  const longueur = champMotDePasse.value.length;
  if (modeInscription && longueur < 8) {
    afficherErreur("mot_de_passe", "Au moins 8 caractères");
    valide = false;
  } else if (!modeInscription && longueur === 0) {
    afficherErreur("mot_de_passe", "Entrez votre mot de passe");
    valide = false;
  }

  if (!valide) {
    evenement.preventDefault();
  }
});
