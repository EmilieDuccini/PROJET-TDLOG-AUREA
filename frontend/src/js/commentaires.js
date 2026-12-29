// Commentaires d'une publication. Utilise creer, depuis, lienProfil et lienAvatar de commun.js.
// Les réponses n'ont qu'un niveau : répondre à une réponse la range au même endroit, avec un « @ » devant.
const LONGUEUR_COMMENTAIRE = 300;

function zoneCommentaires(donnees) {
  const adresse = `/api/posts/${donnees.id}/commentaires`;
  const zone = creer("div", "commentaires");
  const bascule = creer("button", "commentaires-bascule");
  bascule.type = "button";
  const panneau = creer("div", "commentaires-panneau");
  panneau.hidden = true;
  const liste = creer("ul", "commentaires-liste");
  const message = creer("p", "commentaires-message");
  message.setAttribute("role", "status");

  const formulaire = creer("form", "commentaires-formulaire");
  const champ = creer("input");
  champ.type = "text";
  champ.maxLength = LONGUEUR_COMMENTAIRE;
  champ.required = true;
  champ.placeholder = "Ajouter un commentaire…";
  champ.setAttribute("aria-label", "Ton commentaire");
  const envoi = creer("button", "", "Publier");
  envoi.type = "submit";
  const visee = creer("div", "reponse-visee");
  const viseeTexte = creer("span");
  const viseeFermer = bouton("reponse-annuler", "Ne plus répondre à ce commentaire", "x");
  visee.append(viseeTexte, viseeFermer);
  visee.hidden = true;
  formulaire.append(champ, envoi);
  panneau.append(liste, message, visee, formulaire);
  zone.append(bascule, panneau);

  let charge = false;
  let cible = null; // le commentaire auquel on est en train de répondre
  const fils = new Map(); // identifiant d'un commentaire principal -> son fil de réponses

  function actualiser() {
    const n = donnees.commentaires;
    bascule.setAttribute("aria-expanded", String(!panneau.hidden));
    if (!panneau.hidden) {
      bascule.textContent = "Masquer les commentaires";
    } else if (n === 0) {
      bascule.textContent = "Aucun commentaire";
    } else {
      bascule.textContent = n === 1 ? "Voir le commentaire" : `Voir les ${n} commentaires`;
    }
  }

  function viser(commentaire) {
    cible = commentaire;
    visee.hidden = !cible;
    champ.placeholder = cible ? "Ta réponse…" : "Ajouter un commentaire…";
    if (cible) {
      viseeTexte.textContent = `Réponse à ${cible.profil ? cible.auteur : "l'autrice"}`;
      champ.focus({ preventScroll: true });
      formulaire.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }

  function ligne(balise, commentaire, fil) {
    const element = creer(balise, "commentaire");
    element.id = `commentaire-${commentaire.id}`;
    const corps = creer("div", "commentaire-corps");
    const texte = creer("p");
    if (commentaire.reponse_a) {
      texte.append(lienProfil(commentaire.reponse_a, "mention", `@${commentaire.reponse_a.nom}`), " ");
    }
    texte.append(commentaire.contenu);
    const pied = creer("div", "commentaire-pied");
    const repondre = creer("button", "repondre", "Répondre");
    repondre.type = "button";
    repondre.addEventListener("click", () => viser(commentaire));
    pied.append(creer("span", "meta", depuis(commentaire.date)), repondre);
    corps.append(lienProfil(commentaire, "auteur", commentaire.auteur), texte, pied);
    element.append(lienAvatar(commentaire), corps);
    if (commentaire.a_moi) {
      const corbeille = creer("button", "supprimer", "Supprimer");
      corbeille.type = "button";
      corbeille.addEventListener("click", () => {
        const n = commentaire.parent ? 0 : fil.reponses.size;
        const suite = n > 1 ? ` et ses ${n} réponses` : n === 1 ? " et sa réponse" : "";
        confirmer(`Supprimer ce commentaire${suite} ?`, "Supprimer", () => retirer(commentaire, fil, corbeille));
      });
      pied.appendChild(corbeille);
    }
    return element;
  }

  function creerFil(commentaire) {
    const element = creer("li", "commentaire-fil");
    const suite = creer("ul", "reponses");
    suite.hidden = true;
    const voir = creer("button", "reponses-bascule");
    voir.type = "button";
    const fil = {
      element,
      reponses: new Map(), // identifiant d'une réponse -> sa ligne
      montrer(ouvert) {
        const n = fil.reponses.size;
        suite.hidden = !ouvert || !n;
        voir.hidden = !n;
        voir.setAttribute("aria-expanded", String(!suite.hidden));
        voir.textContent = !suite.hidden ? "Masquer les réponses" : n > 1 ? `Voir les ${n} réponses` : "Voir la réponse";
      },
      ajouter(reponse) {
        const nouvelle = ligne("li", reponse, fil);
        fil.reponses.set(reponse.id, nouvelle);
        suite.appendChild(nouvelle);
        fil.montrer(!suite.hidden);
        return nouvelle;
      },
      oublier(reponse) {
        fil.reponses.get(reponse.id).remove();
        fil.reponses.delete(reponse.id);
        fil.montrer(!suite.hidden);
      },
    };
    voir.addEventListener("click", () => fil.montrer(suite.hidden));
    element.append(ligne("div", commentaire, fil), suite, voir);
    fil.montrer(false);
    return fil;
  }

  // Une réponse va sous son commentaire ; le serveur envoie toujours celui-ci avant elle.
  function ranger(commentaire) {
    if (commentaire.parent) {
      return fils.get(commentaire.parent).ajouter(commentaire);
    }
    const fil = creerFil(commentaire);
    fils.set(commentaire.id, fil);
    liste.appendChild(fil.element);
    return fil.element;
  }

  async function charger() {
    envoi.disabled = true;
    message.textContent = "Chargement…";
    try {
      const reponse = await appeler(adresse);
      liste.replaceChildren();
      fils.clear();
      reponse.commentaires.forEach(ranger);
      donnees.commentaires = reponse.commentaires.length;
      charge = true;
      message.textContent = "";
    } catch (erreur) {
      message.textContent = "Impossible de charger les commentaires. Ferme et rouvre pour réessayer.";
    } finally {
      envoi.disabled = false;
    }
  }

  // Depuis la cloche : /publication/12#commentaire-34 ouvre les commentaires sur le bon.
  async function montrer(identifiant) {
    panneau.hidden = false;
    actualiser();
    await charger();
    const trouve = zone.querySelector(`#commentaire-${identifiant}`);
    if (trouve) {
      const parent = trouve.closest(".commentaire-fil");
      fils.forEach((fil) => fil.element === parent && fil.montrer(true));
      trouve.scrollIntoView({ block: "center" });
    }
  }

  async function retirer(commentaire, fil, corbeille) {
    corbeille.disabled = true;
    try {
      await appeler(`/api/commentaires/${commentaire.id}`, { method: "DELETE" });
      if (commentaire.parent) {
        fil.oublier(commentaire);
        donnees.commentaires -= 1;
      } else {
        fil.element.remove();
        fils.delete(commentaire.id);
        donnees.commentaires -= 1 + fil.reponses.size;
      }
      if (cible && (cible.id === commentaire.id || cible.parent === commentaire.id)) {
        viser(null);
      }
      message.textContent = "";
    } catch (erreur) {
      corbeille.disabled = false;
      message.textContent = "Le commentaire n'a pas pu être supprimé. Réessaie.";
    }
  }

  function basculer() {
    panneau.hidden = !panneau.hidden;
    actualiser();
    if (!panneau.hidden) {
      champ.focus();
      if (!charge) {
        charger();
      }
    }
  }

  formulaire.addEventListener("submit", async (evenement) => {
    evenement.preventDefault();
    const contenu = champ.value.trim();
    if (!contenu || envoi.disabled) {
      return;
    }
    envoi.disabled = true;
    const ciblee = cible;
    try {
      const nouveau = await appeler(adresse, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ contenu, reponse_a: ciblee && ciblee.id }),
      });
      const element = ranger(nouveau);
      if (nouveau.parent) {
        fils.get(nouveau.parent).montrer(true);
        element.scrollIntoView({ block: "center", behavior: "smooth" });
      }
      if (cible === ciblee) {
        viser(null);
      }
      donnees.commentaires += 1;
      champ.value = "";
      message.textContent = "";
    } catch (erreur) {
      message.textContent = "Ton commentaire n'a pas pu être publié. Réessaie.";
    } finally {
      envoi.disabled = false;
    }
  });

  viseeFermer.addEventListener("click", () => {
    viser(null);
    champ.focus();
  });
  // Échap annule la réponse sans fermer la fenêtre du profil où la publication est peut-être ouverte.
  formulaire.addEventListener("keydown", (evenement) => {
    if (evenement.key === "Escape" && cible) {
      evenement.preventDefault();
      evenement.stopPropagation();
      viser(null);
    }
  });

  bascule.addEventListener("click", basculer);
  actualiser();
  const demande = window.location.hash.match(/^#commentaire-(\d+)$/);
  if (demande && window.location.pathname === donnees.adresse) {
    montrer(demande[1]);
  }
  return { zone, basculer };
}
