// Commentaires d'une publication. Utilise creer, depuis, lienProfil et lienAvatar de publication.js.
const LONGUEUR_COMMENTAIRE = 300;

async function appeler(adresse, options) {
  const reponse = await fetch(adresse, options);
  if (reponse.status === 401) {
    window.location.href = "/connexion";
  }
  if (!reponse.ok) {
    throw new Error(`Erreur ${reponse.status}`);
  }
  return reponse.json();
}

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
  formulaire.append(champ, envoi);
  panneau.append(liste, message, formulaire);
  zone.append(bascule, panneau);

  let charge = false;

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

  function ligne(commentaire) {
    const element = creer("li", "commentaire");
    const corps = creer("div", "commentaire-corps");
    corps.append(
      lienProfil(commentaire, "auteur", commentaire.auteur),
      creer("p", "", commentaire.contenu),
      creer("span", "meta", depuis(commentaire.date))
    );
    element.append(lienAvatar(commentaire), corps);
    if (commentaire.a_moi) {
      const corbeille = creer("button", "supprimer", "Supprimer");
      corbeille.type = "button";
      corbeille.addEventListener("click", () => retirer(commentaire, element, corbeille));
      element.appendChild(corbeille);
    }
    return element;
  }

  async function charger() {
    envoi.disabled = true;
    message.textContent = "Chargement…";
    try {
      const reponse = await appeler(adresse);
      liste.replaceChildren(...reponse.commentaires.map(ligne));
      donnees.commentaires = reponse.commentaires.length;
      charge = true;
      message.textContent = "";
    } catch (erreur) {
      message.textContent = "Impossible de charger les commentaires. Ferme et rouvre pour réessayer.";
    } finally {
      envoi.disabled = false;
    }
  }

  async function retirer(commentaire, element, corbeille) {
    if (!window.confirm("Supprimer ce commentaire ?")) {
      return;
    }
    corbeille.disabled = true;
    try {
      await appeler(`/api/commentaires/${commentaire.id}`, { method: "DELETE" });
      element.remove();
      donnees.commentaires -= 1;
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
    try {
      const nouveau = await appeler(adresse, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ contenu }),
      });
      liste.appendChild(ligne(nouveau));
      donnees.commentaires += 1;
      champ.value = "";
      message.textContent = "";
    } catch (erreur) {
      message.textContent = "Ton commentaire n'a pas pu être publié. Réessaie.";
    } finally {
      envoi.disabled = false;
    }
  });

  bascule.addEventListener("click", basculer);
  actualiser();
  return { zone, basculer };
}
