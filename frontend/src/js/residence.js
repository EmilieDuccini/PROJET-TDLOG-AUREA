// Page d'accueil : les fenêtres, les sorties, le coup de main et les dernières nouvelles.
const donneesAccueil = JSON.parse(document.getElementById("donnees-accueil").textContent);

// ---------- Les fenêtres ----------

const fenetres = document.querySelectorAll("[data-fenetre]");
const fiches = document.querySelectorAll("[data-fiche]");

fenetres.forEach((fenetre) => {
  fenetre.addEventListener("click", () => {
    // Rien n'est envoyé au serveur : regarder une fille puis une autre reste secret.
    fenetres.forEach((autre) => autre.setAttribute("aria-pressed", String(autre === fenetre)));
    fiches.forEach((fiche) => {
      fiche.hidden = fiche.dataset.fiche !== fenetre.dataset.fenetre;
    });
    const fiche = document.querySelector(`[data-fiche="${fenetre.dataset.fenetre}"]`);
    if (fiche.getBoundingClientRect().top > window.innerHeight - 160) {
      fiche.scrollIntoView({ behavior: mouvementReduit ? "auto" : "smooth", block: "center" });
    }
  });
});

document.querySelectorAll("[data-signe]").forEach((signe) => {
  const fiche = signe.closest(".fiche");
  const note = fiche.querySelector(".fiche-note");
  const noteDepart = [...note.childNodes];
  const libelleDepart = signe.textContent;

  function noterEnvoi() {
    const annuler = creer("button", "lien-simple", "Annuler");
    annuler.type = "button";
    annuler.addEventListener("click", async () => {
      annuler.disabled = true;
      try {
        await appeler(`/api/rencontres/${signe.dataset.signe}`, { method: "DELETE" });
        signe.textContent = libelleDepart;
        signe.classList.remove("choisi");
        signe.disabled = false;
        note.replaceChildren(...noteDepart);
      } catch (erreur) {
        annuler.disabled = false;
        afficherMessage(erreur.message);
      }
    });
    note.replaceChildren(icone("bell"), creer("span", "", `La cloche te préviendra si ${fiche.dataset.prenom} te dit oui.`), annuler);
  }

  signe.addEventListener("click", async () => {
    signe.disabled = true;
    try {
      const reponse = await envoyerChoix(signe.dataset.signe, "amie");
      signe.classList.add("choisi");
      if (reponse.amies) {
        signe.textContent = "Vous êtes amies";
        note.replaceChildren(icone("heart-handshake"), creer("span", "", "Ses moyens de contact sont sur son profil."));
        await feterAmitie(reponse);
      } else {
        signe.textContent = "Signe envoyé";
        noterEnvoi();
      }
    } catch (erreur) {
      signe.disabled = false;
      afficherMessage(erreur.message);
    }
  });
});

// ---------- Les sorties ----------

// Quelques visages et une phrase : « Lina vient seule aussi. Retrouvez-vous à l'entrée. »
// S'il y a des visages, la ligne ouvre le menu « Qui y va ? ».
function quiVient(sortie) {
  if (!sortie.visages.length) {
    const qui = creer("p", "sortie-qui");
    qui.appendChild(creer("span", "", sortie.phrase));
    return qui;
  }
  const qui = creer("button", "sortie-qui");
  qui.type = "button";
  const pile = creer("span", "visages");
  sortie.visages.forEach((visage) => pile.appendChild(lienAvatar({ ...visage, profil: null })));
  qui.append(pile, creer("span", "", sortie.phrase));
  brancherParticipantes(qui, sortie.id, () => ({ seule: sortie.seule, participe: sortie.seule }));
  return qui;
}

function afficherPiedSortie(pied, sortie) {
  pied.replaceChildren(quiVient(sortie));
  if (!sortie.avec_bouton) {
    return;
  }
  const venir = creer("button", sortie.seule ? "bouton-seule choisi" : "bouton-seule");
  venir.type = "button";
  venir.setAttribute("aria-pressed", String(sortie.seule));
  if (sortie.seule) {
    venir.append(icone("check"), creer("span", "", "Tu viens"));
  } else {
    venir.textContent = "Je viens seule";
  }
  venir.addEventListener("click", async () => {
    venir.disabled = true;
    try {
      const reponse = await appeler(`/api/evenements/${sortie.id}/seule`, { method: sortie.seule ? "DELETE" : "PUT" });
      afficherPiedSortie(pied, reponse.sortie);
      pied.querySelector(".bouton-seule").focus({ preventScroll: true });
    } catch (erreur) {
      venir.disabled = false;
      afficherMessage(erreur.message);
    }
  });
  pied.appendChild(venir);
}

donneesAccueil.sorties.forEach((sortie) => {
  afficherPiedSortie(document.querySelector(`[data-sortie="${sortie.id}"]`), sortie);
});

// ---------- Le coup de main ----------

const besoinsRapides = document.getElementById("besoins-rapides");

besoinsRapides.querySelectorAll("[data-besoin]").forEach((besoin) => {
  besoin.addEventListener("click", () => {
    demanderBesoin(besoin, besoinsRapides.dataset.campus, () => {
      afficherMessage("C'est demandé. La cloche te préviendra des réponses.");
    });
  });
});

function afficherDemande(emplacement, donnees) {
  const { entraide } = donnees;
  const texte = creer("p", "a-aider-texte");
  texte.append(
    donnees.anonyme ? creer("b", "", "Quelqu'une") : lienProfil(donnees, "auteur", donnees.auteur.split(" ")[0]),
    document.createTextNode(" a besoin d'un coup de main : "),
    creer("b", "", entraide.titre),
    document.createTextNode(entraide.lieu ? ` (${entraide.lieu}).` : ".")
  );
  let boutons = null;
  const actualiser = () => {
    const nouveaux = boutonsEntraide(donnees, actualiser);
    if (boutons) {
      boutons.replaceWith(nouveaux);
    } else {
      emplacement.append(lienAvatar(donnees), texte, nouveaux);
    }
    boutons = nouveaux;
  };
  actualiser();
}

if (donneesAccueil.demande) {
  afficherDemande(document.getElementById("a-aider"), donneesAccueil.demande);
} else {
  document.getElementById("a-aider").appendChild(creer("p", "a-aider-texte", "Personne n'attend d'aide pour l'instant."));
}

// ---------- Les nouvelles ----------

const listeNouvelles = document.getElementById("nouvelles");
const choixNouvelles = document.querySelectorAll("[data-nouvelles]");
let versionNouvelles = 0;

function bulleReponse(reponse) {
  const ligne = creer("div", "nouvelle-reponse");
  const bulle = creer("p");
  const nom = reponse.profil ? reponse.auteur.split(" ")[0] : reponse.auteur;
  bulle.append(lienProfil(reponse, "auteur", reponse.a_moi ? "Toi" : nom), document.createTextNode(` ${reponse.contenu}`));
  ligne.append(lienAvatar(reponse), bulle);
  return ligne;
}

function champReponse(donnees, apresEnvoi) {
  const prenom = donnees.anonyme ? "elle" : donnees.auteur.split(" ")[0];
  const formulaire = creer("form", "nouvelle-repondre");
  const champ = creer("input");
  Object.assign(champ, { type: "text", maxLength: 300, required: true, placeholder: donnees.anonyme ? "Lui répondre" : `Répondre à ${prenom}` });
  champ.setAttribute("aria-label", champ.placeholder);
  const envoi = bouton("nouvelle-envoi", "Envoyer ta réponse", "send-2");
  envoi.type = "submit";
  formulaire.append(champ, envoi);
  formulaire.addEventListener("submit", async (evenement) => {
    evenement.preventDefault();
    const contenu = champ.value.trim();
    if (!contenu || envoi.disabled) {
      return;
    }
    envoi.disabled = true;
    try {
      apresEnvoi(await envoyerJson(`${adresseApi}/${donnees.id}/commentaires`, { contenu }));
      champ.value = "";
    } catch (erreur) {
      afficherMessage("Ta réponse n'a pas pu être envoyée. Réessaie.");
    } finally {
      envoi.disabled = false;
    }
  });
  return formulaire;
}

function carteNouvelle(donnees) {
  const article = creer("article", "nouvelle");
  const entete = creer("header", "nouvelle-entete");
  const infos = creer("div");
  const meta = creer("a", "meta", [donnees.ecole, depuis(donnees.date)].filter(Boolean).join(" · "));
  meta.href = donnees.adresse;
  infos.append(lienProfil(donnees, "auteur", donnees.auteur), meta);
  const garder = bouton("nouvelle-garder", "Enregistrer", "bookmark");
  afficherEnregistre(donnees, garder);
  garder.addEventListener("click", () => basculerEnregistre(donnees, garder));
  entete.append(lienAvatar(donnees), infos, garder);
  article.appendChild(entete);

  if (donnees.photos.length) {
    article.appendChild(blocPhotos(donnees.photos, donnees.adresse));
  }
  if (donnees.contenu) {
    const texte = creer("p", donnees.photos.length ? "nouvelle-legende" : "nouvelle-texte");
    ajouterTexte(texte, donnees);
    article.appendChild(texte);
  }

  let reponse = donnees.derniere_reponse ? bulleReponse(donnees.derniere_reponse) : null;
  if (reponse) {
    article.appendChild(reponse);
  }
  const pied = creer("div", "nouvelle-pied");
  const aime = bouton("nouvelle-aime", "J'aime", "heart");
  // basculerAime tient aussi un compteur : ici on préfère les réponses aux chiffres, il reste caché.
  const compteur = creer("span");
  afficherAime(donnees, aime, compteur);
  aime.addEventListener("click", () => basculerAime(donnees, aime, compteur));
  pied.append(champReponse(donnees, (nouvelle) => {
    const bulle = bulleReponse(nouvelle);
    if (reponse) {
      reponse.replaceWith(bulle);
    } else {
      article.insertBefore(bulle, pied);
    }
    reponse = bulle;
  }), aime);
  article.appendChild(pied);
  return article;
}

async function chargerNouvelles(choix) {
  versionNouvelles += 1;
  const maVersion = versionNouvelles;
  choixNouvelles.forEach((bascule) => bascule.setAttribute("aria-pressed", String(bascule.dataset.nouvelles === choix)));
  try {
    const { posts } = await appeler(`${listeNouvelles.dataset.api}${choix === "amies" ? "?amies=1" : ""}`);
    if (maVersion !== versionNouvelles) {
      return;
    }
    listeNouvelles.replaceChildren(...posts.map(carteNouvelle));
    if (!posts.length) {
      listeNouvelles.appendChild(creer("p", "section-vide", choix === "amies"
        ? "Rien pour l'instant du côté de tes amies."
        : "Personne n'a encore publié. Lance-toi la première !"));
    }
  } catch (erreur) {
    listeNouvelles.replaceChildren(creer("p", "section-vide", "Impossible de charger les nouvelles. Recharge la page."));
  }
}

choixNouvelles.forEach((bascule) => {
  bascule.addEventListener("click", () => {
    // Le même réglage sert à la page du fil : « Voir plus » garde le choix.
    sessionStorage.setItem("fil-amies", bascule.dataset.nouvelles === "amies" ? "oui" : "non");
    chargerNouvelles(bascule.dataset.nouvelles);
  });
});

chargerNouvelles(sessionStorage.getItem("fil-amies") === "oui" ? "amies" : "toutes");
