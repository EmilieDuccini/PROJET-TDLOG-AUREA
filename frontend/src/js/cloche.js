// La cloche : ce qui attend une réponse d'abord, le reste derrière « Voir plus ».
const cloche = document.getElementById("cloche");

function grappeVisages(ligne) {
  const grappe = creer("span", "avis-visages");
  if (!ligne.visages.length) {
    grappe.appendChild(creer("span", "avatar avis-icone"));
    grappe.lastChild.appendChild(icone(ligne.icone));
  }
  ligne.visages.forEach((visage) => grappe.appendChild(lienAvatar(visage)));
  if (ligne.reste) {
    grappe.appendChild(creer("span", "avatar avis-reste", `+${ligne.reste}`));
  }
  return grappe;
}

function listeAvis(lignes) {
  const liste = creer("ul", "avis-liste");
  lignes.forEach((ligne) => {
    const lien = creer("a", "avis");
    lien.href = ligne.adresse;
    const texte = creer("span", "avis-texte");
    const phrase = creer("span");
    if (ligne.qui) {
      phrase.append(creer("b", "", ligne.qui), " ");
    }
    phrase.append(ligne.phrase);
    texte.append(phrase, creer("small", "", ligne.detail));
    lien.append(grappeVisages(ligne), texte);
    if (ligne.nouveau) {
      const point = creer("span", "avis-point");
      point.appendChild(creer("span", "visuel-cache", "Nouveau"));
      lien.appendChild(point);
    }
    const element = creer("li");
    element.appendChild(lien);
    liste.appendChild(element);
  });
  return liste;
}

function boutonSuite(suite) {
  const voir = creer("button", "avis-suite");
  voir.type = "button";
  const afficher = (ouverte) => {
    suite.hidden = !ouverte;
    voir.setAttribute("aria-expanded", String(ouverte));
    voir.replaceChildren(creer("span", "", ouverte ? "Voir moins" : "Voir plus"), icone(ouverte ? "chevron-up" : "chevron-down"));
  };
  voir.addEventListener("click", () => afficher(suite.hidden));
  afficher(false);
  return voir;
}

function remplirCloche(corps, { attend, suite }) {
  corps.replaceChildren();
  if (attend.length) {
    corps.appendChild(listeAvis(attend));
  } else {
    const invitation = creer("p", "avis-invitation", "Personne n'attend ta réponse. Et si c'était toi qui faisais signe ? ");
    const lien = creer("a", "", "Voir des profils");
    lien.href = cloche.dataset.rencontres;
    invitation.appendChild(lien);
    corps.appendChild(invitation);
  }
  if (suite.length) {
    const reste = creer("div", "avis-reste-liste");
    suite.forEach((groupe) => reste.append(creer("h3", "", groupe.titre), listeAvis(groupe.lignes)));
    corps.append(reste, boutonSuite(reste));
  }
}

async function ouvrirCloche() {
  const panneau = creer("dialog", "cloche-panneau");
  panneau.setAttribute("aria-label", "Pour toi");
  const entete = creer("header");
  const fermer = bouton("cloche-fermer", "Fermer", "x");
  entete.append(creer("h2", "", "On t'attend"), fermer);
  const corps = creer("div", "cloche-corps");
  corps.appendChild(creer("p", "avis-invitation", "Un instant…"));
  panneau.append(entete, corps);
  document.body.appendChild(panneau);

  fermer.addEventListener("click", () => panneau.close());
  // Une réponse sur la page déjà ouverte ne recharge rien : il faut découvrir la page.
  corps.addEventListener("click", (evenement) => {
    if (evenement.target.closest("a")) {
      panneau.close();
    }
  });
  // Un clic sur le voile arrive sur le dialogue lui-même, jamais sur son contenu.
  panneau.addEventListener("click", (evenement) => {
    if (evenement.target === panneau) {
      panneau.close();
    }
  });
  panneau.addEventListener("close", () => {
    panneau.remove();
    cloche.setAttribute("aria-expanded", "false");
  });
  cloche.setAttribute("aria-expanded", "true");
  panneau.showModal();

  try {
    remplirCloche(corps, await appeler(cloche.dataset.api));
  } catch (erreur) {
    corps.replaceChildren(creer("p", "avis-invitation", "Impossible de charger la cloche. Réessaie dans un instant."));
  }
}

cloche.addEventListener("click", ouvrirCloche);
