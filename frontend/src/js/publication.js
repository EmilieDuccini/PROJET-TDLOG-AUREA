// Carte d'une publication, commune à l'accueil et aux profils.
const adresseApi = "/api/posts";

async function supprimer(donnees, article, apresChangement) {
  try {
    const reponse = await fetch(`${adresseApi}/${donnees.id}/supprimer`, { method: "POST" });
    if (!reponse.ok) {
      throw new Error(`Erreur ${reponse.status}`);
    }
    article.remove();
    apresChangement();
  } catch (erreur) {
    afficherMessage("La publication n'a pas pu être supprimée. Réessaie.");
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
    afficherMessage("Ton j'aime n'a pas pu être enregistré. Réessaie.");
  } finally {
    aime.disabled = false;
    afficherAime(donnees, aime, nombre);
  }
}

function blocPhoto(adresse) {
  const photo = creer("div", "photo");
  const image = creer("img");
  image.alt = "";
  image.loading = "lazy";
  image.decoding = "async";
  image.addEventListener("load", () => {
    image.classList.add("chargee");
    photo.classList.add("prete");
  });
  image.src = adresse;
  photo.appendChild(image);
  return photo;
}

function carteSquelette() {
  const article = creer("article", "publication squelette");
  const entete = creer("div", "publication-entete");
  entete.appendChild(creer("div", "avatar squelette-bloc"));
  const lignes = creer("div", "squelette-lignes");
  lignes.append(creer("div", "squelette-ligne squelette-bloc"), creer("div", "squelette-ligne court squelette-bloc"));
  entete.appendChild(lignes);
  article.append(entete, creer("div", "photo squelette-bloc"));
  return article;
}

function etapeSignalement(corps, fermer, donnees) {
  corps.replaceChildren(creer("p", "feuille-titre", "Pourquoi signales-tu cette publication ?"));
  appeler("/api/motifs-signalement").then((reponse) => {
    reponse.motifs.forEach((motif) => {
      corps.appendChild(optionFeuille("flag", motif.libelle, async () => {
        try {
          await appeler(`${adresseApi}/${donnees.id}/signaler`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ motif: motif.code }),
          });
          fermer();
          afficherMessage("Merci, ton signalement a bien été envoyé.");
        } catch (erreur) {
          afficherMessage("Le signalement n'a pas pu être envoyé. Réessaie.");
        }
      }));
    });
  }).catch(() => corps.appendChild(creer("p", "feuille-titre", "Impossible de charger les motifs.")));
}

async function mettreEnSourdine(donnees, fermer) {
  try {
    await appeler(`/api/utilisatrices/${donnees.auteur_id}/sourdine`, { method: "PUT" });
    fermer();
    document.querySelectorAll(`article.publication[data-auteur="${donnees.auteur_id}"]`)
      .forEach((article) => article.remove());
    afficherMessage(`Tu ne verras plus les publications de ${donnees.auteur}.`);
  } catch (erreur) {
    afficherMessage("La mise en sourdine a échoué. Réessaie.");
  }
}

function choisirVisibilite(donnees, apresChangement) {
  proposerVisibilite({
    titre: "Qui peut voir cette publication ?",
    actuel: donnees.visibilite,
    enregistrer: async (visibilite) => {
      Object.assign(donnees, await envoyerJson(`${adresseApi}/${donnees.id}/visibilite`, { visibilite }, "PUT"));
      afficherMessage(donnees.reservee ? "Seules tes amies la voient." : "Tout le monde la voit.");
      apresChangement();
    },
  });
}

function ouvrirOptions(donnees, article, apresChangement, actualiser) {
  ouvrirFeuille((corps, fermer) => {
    if (donnees.a_moi) {
      if (donnees.type === "classique" && !donnees.anonyme) {
        corps.appendChild(optionFeuille(donnees.reservee ? "lock" : "world", "Choisir qui peut la voir", () => {
          fermer();
          choisirVisibilite(donnees, () => {
            actualiser();
            apresChangement();
          });
        }));
      }
      corps.appendChild(optionFeuille("trash", "Supprimer la publication", () => {
        fermer();
        confirmer("Supprimer cette publication pour de bon ?", "Supprimer", () => supprimer(donnees, article, apresChangement));
      }, true));
    } else {
      corps.appendChild(optionFeuille("flag", "Signaler la publication", () => etapeSignalement(corps, fermer, donnees)));
      if (!donnees.anonyme) {
        corps.appendChild(optionFeuille("volume-off", `Mettre ${donnees.auteur} en sourdine`, () => mettreEnSourdine(donnees, fermer)));
      }
    }
    corps.appendChild(optionFeuille("x", "Annuler", fermer));
  });
}

function afficherEnregistre(donnees, bouton) {
  bouton.classList.toggle("actif", donnees.enregistre_par_moi);
  bouton.setAttribute("aria-pressed", String(donnees.enregistre_par_moi));
  bouton.firstChild.className = donnees.enregistre_par_moi ? "ti ti-bookmark-filled" : "ti ti-bookmark";
}

async function basculerEnregistre(donnees, bouton) {
  if (bouton.disabled) {
    return;
  }
  bouton.disabled = true;
  const avant = donnees.enregistre_par_moi;
  donnees.enregistre_par_moi = !avant;
  afficherEnregistre(donnees, bouton);
  bouton.classList.remove("rebond");
  void bouton.offsetWidth;
  bouton.classList.add("rebond");
  try {
    const reponse = await appeler(`${adresseApi}/${donnees.id}/sauvegarde`, {
      method: donnees.enregistre_par_moi ? "PUT" : "DELETE",
    });
    donnees.enregistre_par_moi = reponse.enregistre_par_moi;
    // Le profil écoute ce signal pour tenir à jour son onglet « Enregistrées ».
    document.dispatchEvent(new CustomEvent("enregistrement", { detail: donnees }));
  } catch (erreur) {
    donnees.enregistre_par_moi = avant;
    afficherMessage("L'enregistrement a échoué. Réessaie.");
  } finally {
    bouton.disabled = false;
    afficherEnregistre(donnees, bouton);
  }
}

function ajouterTexte(element, donnees) {
  let reste = donnees.contenu;
  const mentions = [...donnees.mentions].sort((a, b) => b.nom.length - a.nom.length);
  while (reste) {
    let trouvee = null;
    let position = reste.length;
    mentions.forEach((mention) => {
      const rang = reste.indexOf(`@${mention.nom}`);
      if (rang !== -1 && rang < position) {
        trouvee = mention;
        position = rang;
      }
    });
    element.appendChild(document.createTextNode(reste.slice(0, position)));
    if (!trouvee) {
      return;
    }
    element.appendChild(lienProfil(trouvee, "mention", `@${trouvee.nom}`));
    reste = reste.slice(position + trouvee.nom.length + 1);
  }
}

function ligneInfo(nomIcone, texte) {
  const ligne = creer("p", "ligne-info");
  ligne.append(icone(nomIcone), creer("span", "", texte));
  return ligne;
}

// « Priya », « Lina et Priya », « Jeanne, Lina et Priya », « Aminata, Jeanne et 3 autres amies »
function phraseAmies({ amies, officiel }) {
  const noms = amies.length > 3 ? [...amies.slice(0, 2), `${amies.length - 2} autres amies`] : amies;
  const liste = noms.length > 1 ? `${noms.slice(0, -1).join(", ")} et ${noms[noms.length - 1]}` : noms[0];
  if (officiel) {
    return `${liste} y ${amies.length > 1 ? "vont" : "va"}`;
  }
  return `${liste} ${amies.length > 1 ? "sont intéressées" : "est intéressée"}`;
}

function blocEvenement(donnees) {
  const { evenement } = donnees;
  const bloc = creer("div", evenement.officiel ? "bloc-evenement officiel" : "bloc-evenement");
  const quand = new Date(evenement.date.replace(" ", "T"));
  const jour = creer("div", "jour");
  jour.append(
    creer("span", "", quand.toLocaleDateString("fr-FR", { weekday: "short" })),
    creer("b", "", String(quand.getDate())),
    creer("span", "", quand.toLocaleDateString("fr-FR", { month: "short" }))
  );
  const infos = creer("div", "bloc-infos");
  if (evenement.officiel) {
    const badge = creer("span", "badge-officiel");
    badge.append(icone("rosette-discount-check"), creer("span", "", `Soirée officielle · ${evenement.organisateur}`));
    infos.appendChild(badge);
  }
  const heure = quand.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  infos.append(creer("h2", "bloc-titre", evenement.titre), ligneInfo("clock", heure), ligneInfo("map-pin", evenement.lieu));
  if (evenement.amies.length) {
    infos.appendChild(ligneInfo("heart-handshake", phraseAmies(evenement)));
  }
  bloc.append(jour, infos);
  if (!evenement.avec_bouton) {
    return bloc;
  }

  const pied = creer("div", "bloc-pied");
  const participer = creer("button", "bouton-principal");
  participer.type = "button";
  const compteur = creer("p", "compteur-filles");
  const actualiser = () => {
    const n = evenement.participantes;
    const libelle = evenement.officiel ? "J'y vais" : "Je suis intéressée";
    participer.replaceChildren(icone(evenement.participe ? "check" : evenement.officiel ? "confetti" : "star"), creer("span", "", libelle));
    participer.classList.toggle("choisi", evenement.participe);
    participer.setAttribute("aria-pressed", String(evenement.participe));
    const suite = evenement.officiel
      ? (n > 1 ? " filles y vont" : " fille y va")
      : (n > 1 ? " intéressées" : " intéressée");
    compteur.replaceChildren(creer("b", "", String(n)), document.createTextNode(suite));
  };
  participer.addEventListener("click", async () => {
    participer.disabled = true;
    try {
      Object.assign(evenement, await appeler(`/api/evenements/${donnees.id}/participation`, {
        method: evenement.participe ? "DELETE" : "PUT",
      }));
      actualiser();
    } catch (erreur) {
      afficherMessage(erreur.message);
    } finally {
      participer.disabled = false;
    }
  });
  actualiser();
  pied.append(participer, compteur);
  bloc.appendChild(pied);
  return bloc;
}

function blocContact(contact) {
  const bloc = creer("div", "bloc-contact");
  const texte = creer("div", "bloc-infos");
  texte.append(lienProfil(contact, "auteur", contact.auteur), creer("p", "meta", contact.ecole));
  bloc.append(lienAvatar(contact), texte);
  const boutons = creer("div", "bloc-pied");
  if (contact.telephone) {
    [["phone", "Appeler", "tel"], ["message", "SMS", "sms"]].forEach(([nomIcone, libelle, protocole]) => {
      const lien = creer("a", "bouton-principal");
      lien.href = `${protocole}:${contact.telephone}`;
      lien.append(icone(nomIcone), creer("span", "", libelle));
      boutons.appendChild(lien);
    });
    texte.appendChild(creer("p", "", contact.telephone));
  }
  boutons.appendChild(lienProfil(contact, "bouton-discret", "Voir son profil"));
  bloc.appendChild(boutons);
  return bloc;
}

function proposerAide(donnees, apres) {
  const urgent = Boolean(donnees.entraide.besoin);
  ouvrirFeuille((corps, fermer) => {
    corps.append(
      creer("p", "feuille-titre", `Aider : ${donnees.entraide.titre}`),
      creer("p", "feuille-note", urgent
        ? "En confirmant, elle voit ton nom et toi tu vois son profil, pour vous contacter."
        : "Elle recevra ton message et ton nom.")
    );
    const message = champFeuille(corps, urgent ? "Un petit mot (facultatif)" : "Ton message", "textarea", {
      rows: 3, maxLength: 300, placeholder: "J'en ai ! Je suis près de l'entrée, pull vert.",
    });
    validerFeuille(corps, urgent ? "Je peux aider" : "Envoyer", async () => {
      const reponse = await envoyerJson(`/api/entraide/${donnees.id}/aides`, { message: message.value });
      fermer();
      afficherMessage(urgent ? "Merci ! Tu peux maintenant la contacter." : "Merci ! Ton message est envoyé.");
      donnees.entraide.contact = reponse.contact;
      donnees.entraide.aidee_par_moi = true;
      apres();
    });
  });
}

function voirAides(donnees) {
  ouvrirFeuille(async (corps) => {
    corps.appendChild(creer("p", "feuille-titre", "Réponses reçues"));
    try {
      const { aides } = await appeler(`/api/entraide/${donnees.id}/aides`);
      if (!aides.length) {
        corps.appendChild(creer("p", "feuille-note", "Personne n'a répondu pour l'instant."));
      }
      aides.forEach((aide) => {
        const ligne = creer("div", "commentaire");
        const texte = creer("div", "commentaire-corps");
        texte.append(lienProfil(aide, "auteur", aide.auteur), creer("p", "", aide.message), creer("span", "meta", depuis(aide.date)));
        ligne.append(lienAvatar(aide), texte);
        corps.appendChild(ligne);
      });
    } catch (erreur) {
      corps.appendChild(creer("p", "feuille-note", erreur.message));
    }
  });
}

function boutonsEntraide(donnees, apres) {
  const { entraide } = donnees;
  const pied = creer("div", "bloc-pied");
  if (entraide.resolue) {
    pied.appendChild(creer("span", "etiquette regle", "C'est réglé"));
    return pied;
  }
  if (donnees.a_moi) {
    const voir = creer("button", "bouton-principal", `Voir les réponses (${entraide.aides})`);
    voir.type = "button";
    voir.addEventListener("click", () => voirAides(donnees));
    const regler = creer("button", "bouton-discret", "C'est réglé");
    regler.type = "button";
    regler.addEventListener("click", async () => {
      try {
        await appeler(`/api/entraide/${donnees.id}/resolue`, { method: "PUT" });
        entraide.resolue = true;
        apres();
      } catch (erreur) {
        afficherMessage(erreur.message);
      }
    });
    pied.append(voir, regler);
    return pied;
  }
  if (entraide.contact) {
    return blocContact(entraide.contact);
  }
  const aider = creer("button", entraide.aidee_par_moi ? "bouton-principal choisi" : "bouton-principal");
  aider.type = "button";
  aider.append(icone(entraide.aidee_par_moi ? "check" : "heart-handshake"), creer("span", "", entraide.aidee_par_moi ? "Message envoyé" : "Je peux aider"));
  aider.addEventListener("click", () => proposerAide(donnees, apres));
  pied.appendChild(aider);
  return pied;
}

function blocEntraide(donnees) {
  const { entraide } = donnees;
  const bloc = creer("div", "bloc-entraide");
  const infos = creer("div", "bloc-infos");
  infos.appendChild(creer("h2", "bloc-titre", entraide.titre));
  if (entraide.date_besoin) {
    const jour = new Date(`${entraide.date_besoin}T12:00`);
    infos.appendChild(ligneInfo("calendar", `Pour le ${jour.toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" })}`));
  }
  if (entraide.lieu) {
    infos.appendChild(ligneInfo("map-pin", entraide.lieu));
  }
  let pied = null;
  const actualiser = () => {
    const nouveau = boutonsEntraide(donnees, actualiser);
    if (pied) {
      pied.replaceWith(nouveau);
    } else {
      bloc.append(infos, nouveau);
    }
    pied = nouveau;
  };
  actualiser();
  return bloc;
}

function carte(donnees, apresChangement) {
  const article = creer("article", "publication");
  article.dataset.auteur = String(donnees.auteur_id);

  const entete = creer("header", "publication-entete");
  const infos = creer("div");
  infos.appendChild(lienProfil(donnees, "auteur", donnees.auteur));
  const meta = creer("div", "meta");
  const actualiserMeta = () => {
    meta.textContent = [donnees.ecole, depuis(donnees.date)].filter(Boolean).join(" · ");
    if (donnees.reservee) {
      const reservee = creer("span", "meta-amies", "Amies");
      reservee.title = "Réservée aux amies";
      reservee.prepend(icone("lock"));
      meta.append(" · ", reservee);
    }
  };
  actualiserMeta();
  infos.appendChild(meta);
  entete.appendChild(lienAvatar(donnees));
  entete.appendChild(infos);
  const options = bouton("plus", "Plus d'options", "dots");
  options.addEventListener("click", () => ouvrirOptions(donnees, article, apresChangement, actualiserMeta));
  entete.appendChild(options);
  article.appendChild(entete);

  if (donnees.evenement) {
    article.appendChild(blocEvenement(donnees));
  } else if (donnees.entraide) {
    article.appendChild(blocEntraide(donnees));
  }

  if (donnees.photo) {
    article.appendChild(blocPhoto(donnees.photo));
  } else if (donnees.avec_photo) {
    const photo = creer("div", "photo prete");
    photo.style.background = donnees.couleur_photo;
    photo.appendChild(icone("photo"));
    article.appendChild(photo);
  } else if (donnees.contenu) {
    const paragraphe = creer("p", donnees.type === "classique" ? "texte" : "texte secondaire");
    ajouterTexte(paragraphe, donnees);
    article.appendChild(paragraphe);
  }

  const actions = creer("div", "actions");
  const aime = bouton("aime", "J'aime", "heart");
  const enregistrer = bouton("enregistrer", "Enregistrer", "bookmark");
  actions.appendChild(aime);
  const commenter = bouton("commenter", "Commenter", "message-circle");
  actions.appendChild(commenter);
  actions.appendChild(enregistrer);
  article.appendChild(actions);

  const aimes = creer("div", "aimes");
  const nombre = creer("b", "", String(donnees.likes));
  aimes.appendChild(nombre);
  aimes.appendChild(document.createTextNode(" j'aime"));
  article.appendChild(aimes);

  if (donnees.avec_photo && donnees.contenu) {
    const legende = creer("p", "legende");
    legende.appendChild(creer("b", "", donnees.auteur));
    legende.appendChild(document.createTextNode(" "));
    ajouterTexte(legende, donnees);
    article.appendChild(legende);
  }

  const commentaires = zoneCommentaires(donnees);
  article.appendChild(commentaires.zone);
  commenter.addEventListener("click", commentaires.basculer);

  afficherAime(donnees, aime, nombre);
  afficherEnregistre(donnees, enregistrer);
  aime.addEventListener("click", () => basculerAime(donnees, aime, nombre));
  enregistrer.addEventListener("click", () => basculerEnregistre(donnees, enregistrer));

  return article;
}
