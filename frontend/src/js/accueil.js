const fil = document.getElementById("fil");
const etat = document.getElementById("etat-fil");
const adresseApi = fil.dataset.api;

let curseur = null;
let enChargement = false;
let termine = false;

function creer(balise, classe, texte) {
  const element = document.createElement(balise);
  if (classe) {
    element.className = classe;
  }
  if (texte !== undefined) {
    element.textContent = texte;
  }
  return element;
}

function icone(nom) {
  const element = document.createElement("i");
  element.className = `ti ti-${nom}`;
  return element;
}

function bouton(classe, etiquette, nomIcone) {
  const element = creer("button", classe);
  element.type = "button";
  element.setAttribute("aria-label", etiquette);
  element.appendChild(icone(nomIcone));
  return element;
}

function depuis(dateSql) {
  const date = new Date(dateSql.replace(" ", "T") + "Z");
  const minutes = Math.max(1, Math.round((Date.now() - date.getTime()) / 60000));
  if (minutes < 60) {
    return `il y a ${minutes} min`;
  }
  const heures = Math.round(minutes / 60);
  if (heures < 24) {
    return `il y a ${heures} h`;
  }
  return `il y a ${Math.round(heures / 24)} j`;
}

async function supprimer(donnees, article) {
  if (!window.confirm("Supprimer cette publication ? Tu ne pourras pas la récupérer.")) {
    return;
  }
  try {
    const reponse = await fetch(`${adresseApi}/${donnees.id}/supprimer`, { method: "POST" });
    if (!reponse.ok) {
      throw new Error(`Erreur ${reponse.status}`);
    }
    article.remove();
    remplirSiCourt();
  } catch (erreur) {
    window.alert("La publication n'a pas pu être supprimée. Réessaie.");
  }
}

function afficherAime(donnees, aime, nombre) {
  aime.classList.toggle("actif", donnees.aime_par_moi);
  aime.setAttribute("aria-pressed", String(donnees.aime_par_moi));
  aime.firstChild.className = donnees.aime_par_moi ? "ti ti-heart-filled" : "ti ti-heart";
  nombre.textContent = String(donnees.likes);
}

async function basculerAime(donnees, aime, nombre) {
  if (aime.disabled) {
    return;
  }
  aime.disabled = true;
  const avant = { aime_par_moi: donnees.aime_par_moi, likes: donnees.likes };

  // On met à jour l'affichage tout de suite, puis on le corrige avec la réponse du serveur.
  donnees.aime_par_moi = !avant.aime_par_moi;
  donnees.likes += donnees.aime_par_moi ? 1 : -1;
  afficherAime(donnees, aime, nombre);
  aime.classList.remove("rebond");
  void aime.offsetWidth;
  aime.classList.add("rebond");

  try {
    const reponse = await fetch(`${adresseApi}/${donnees.id}/aime`, {
      method: donnees.aime_par_moi ? "PUT" : "DELETE",
    });
    if (reponse.status === 401) {
      window.location.href = "/connexion";
      return;
    }
    if (!reponse.ok) {
      throw new Error(`Erreur ${reponse.status}`);
    }
    Object.assign(donnees, await reponse.json());
  } catch (erreur) {
    Object.assign(donnees, avant);
    window.alert("Ton j'aime n'a pas pu être enregistré. Réessaie.");
  } finally {
    aime.disabled = false;
    afficherAime(donnees, aime, nombre);
  }
}

function lienProfil(donnees, classe, texte) {
  const lien = creer("a", classe, texte);
  lien.href = donnees.profil;
  return lien;
}

function carte(donnees) {
  const article = creer("article", "publication");

  const entete = creer("header", "publication-entete");
  const infos = creer("div");
  infos.appendChild(lienProfil(donnees, "auteur", donnees.auteur));
  infos.appendChild(creer("div", "meta", `${donnees.ecole} · ${depuis(donnees.date)}`));
  const avatar = lienProfil(donnees, "avatar", donnees.initiales);
  avatar.setAttribute("aria-hidden", "true");
  avatar.tabIndex = -1;
  entete.appendChild(avatar);
  entete.appendChild(infos);
  if (donnees.a_moi) {
    const corbeille = creer("button", "supprimer", "Supprimer");
    corbeille.type = "button";
    corbeille.addEventListener("click", () => supprimer(donnees, article));
    entete.appendChild(corbeille);
  } else {
    entete.appendChild(bouton("plus", "Plus d'options", "dots"));
  }
  article.appendChild(entete);

  if (donnees.avec_photo) {
    const photo = creer("div", "photo");
    photo.style.background = donnees.couleur_photo;
    photo.appendChild(icone("photo"));
    article.appendChild(photo);
  } else {
    article.appendChild(creer("p", "texte", donnees.contenu));
  }

  const actions = creer("div", "actions");
  const aime = bouton("aime", "J'aime", "heart");
  const envoye = bouton("envoye", "Envoyer", "send");
  const enregistrer = bouton("enregistrer", "Enregistrer", "bookmark");
  actions.appendChild(aime);
  actions.appendChild(bouton("commenter", "Commenter", "message-circle"));
  actions.appendChild(envoye);
  actions.appendChild(enregistrer);
  article.appendChild(actions);

  const aimes = creer("div", "aimes");
  const nombre = creer("b", "", String(donnees.likes));
  aimes.appendChild(nombre);
  aimes.appendChild(document.createTextNode(" j'aime"));
  article.appendChild(aimes);

  if (donnees.avec_photo) {
    const legende = creer("p", "legende");
    legende.appendChild(creer("b", "", donnees.auteur));
    legende.appendChild(document.createTextNode(` ${donnees.contenu}`));
    article.appendChild(legende);
  }

  article.appendChild(creer(
    "div",
    "commentaires",
    donnees.commentaires === 0 ? "Aucun commentaire" : `Voir les ${donnees.commentaires} commentaires`
  ));

  afficherAime(donnees, aime, nombre);
  aime.addEventListener("click", () => basculerAime(donnees, aime, nombre));
  envoye.addEventListener("click", () => envoye.classList.toggle("actif"));
  enregistrer.addEventListener("click", () => enregistrer.classList.toggle("actif"));

  return article;
}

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
    donnees.posts.forEach((post) => fil.appendChild(carte(post)));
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
