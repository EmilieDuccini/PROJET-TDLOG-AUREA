// Carte d'une publication, commune au fil et aux profils.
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

// Une photo seule, ou plusieurs qu'on fait glisser. Le glissement est celui du navigateur
// (scroll-snap, voir accueil.css) ; ici on ne tient que le compteur, les points et les flèches.
function blocPhotos(adresses, lien) {
  const diapos = adresses.map((adresse, rang) => {
    const photo = blocPhoto(adresse);
    if (adresses.length > 1) {
      photo.querySelector("img").alt = `Photo ${rang + 1} sur ${adresses.length}`;
    }
    if (!lien) {
      return photo;
    }
    const cadre = creer("a", "photo-lien");
    cadre.href = lien;
    cadre.setAttribute("aria-label", adresses.length > 1 ? `Voir la publication, photo ${rang + 1} sur ${adresses.length}` : "Voir la publication");
    cadre.appendChild(photo);
    return cadre;
  });
  if (diapos.length === 1) {
    return diapos[0];
  }

  const bloc = creer("div", "diapo");
  const cadre = creer("div", "diapo-cadre");
  const piste = creer("div", "diapo-piste");
  piste.tabIndex = 0;
  piste.setAttribute("role", "group");
  piste.setAttribute("aria-label", `${diapos.length} photos à faire glisser`);
  piste.append(...diapos);
  const compte = creer("span", "diapo-compte");
  const avant = bouton("diapo-fleche avant", "Photo précédente", "chevron-left");
  const apres = bouton("diapo-fleche apres", "Photo suivante", "chevron-right");
  const points = creer("div", "diapo-points");
  points.setAttribute("aria-hidden", "true");
  points.append(...diapos.map(() => creer("span")));
  cadre.append(piste, compte, avant, apres);
  bloc.append(cadre, points);

  let rang = 0;
  const afficherRang = () => {
    compte.textContent = `${rang + 1}/${diapos.length}`;
    avant.disabled = rang === 0;
    apres.disabled = rang === diapos.length - 1;
    [...points.children].forEach((point, i) => point.classList.toggle("actif", i === rang));
  };
  const aller = (cible) => {
    piste.scrollTo({ left: Math.max(0, Math.min(cible, diapos.length - 1)) * piste.clientWidth });
  };
  piste.addEventListener("scroll", () => {
    const nouveau = Math.round(piste.scrollLeft / piste.clientWidth);
    if (nouveau !== rang) {
      rang = nouveau;
      afficherRang();
    }
  }, { passive: true });
  avant.addEventListener("click", () => aller(rang - 1));
  apres.addEventListener("click", () => aller(rang + 1));
  piste.addEventListener("keydown", (evenement) => {
    const pas = { ArrowLeft: -1, ArrowRight: 1 }[evenement.key];
    if (pas) {
      evenement.preventDefault();
      aller(rang + pas);
    }
  });
  afficherRang();
  return bloc;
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

// ---------- Le menu « Qui y va ? » ----------

const APPUI_LONG = 400;
const DELAI_SURVOL = 150;

function listeParticipantes(titre, personnes) {
  const section = creer("section");
  const liste = creer("ul");
  personnes.forEach((personne) => {
    const lien = lienProfil(personne, "participante");
    const texte = creer("span", "participante-texte");
    texte.append(creer("b", "", personne.nom), creer("small", "", personne.ecole));
    // Toute la ligne mène au profil : la photo n'a pas besoin de son propre lien.
    lien.append(lienAvatar({ ...personne, profil: null }), texte, icone("chevron-right"));
    const ligne = creer("li");
    ligne.appendChild(lien);
    liste.appendChild(ligne);
  });
  section.append(creer("h3", "", titre), liste);
  return section;
}

function contenuParticipantes({ seules, autres }, { seule, participe }) {
  const contenu = [];
  if (seules.length) {
    contenu.push(
      listeParticipantes(seules.length > 1 ? "Viennent seules, comme toi" : "Vient seule, comme toi", seules),
      creer("p", "participantes-note", "Retrouvez-vous à l'entrée.")
    );
  } else if (seule) {
    contenu.push(creer("p", "participantes-note", "Tu es la première à venir seule. Les prochaines s'afficheront ici."));
  }
  if (autres.length) {
    contenu.push(listeParticipantes(contenu.length ? "Les autres" : "Qui y va ?", autres));
  } else if (!contenu.length) {
    contenu.push(creer("p", "participantes-note", participe
      ? "Il n'y a que toi pour l'instant. Les prochaines s'afficheront ici."
      : "Personne pour l'instant. Lance-toi la première !"));
  }
  return contenu;
}

// Ouvre la liste des participantes au survol, au toucher, à l'appui long ou au clavier.
function brancherParticipantes(declencheur, identifiant, lireEtat) {
  const panneau = creer("div", "participantes");
  panneau.popover = "auto";
  panneau.setAttribute("role", "dialog");
  panneau.setAttribute("aria-label", "Qui y va ?");
  declencheur.setAttribute("aria-haspopup", "dialog");
  declencheur.setAttribute("aria-expanded", "false");
  let minuterie = null;
  let hauteur = 0;
  const ouvert = () => panneau.isConnected && panneau.matches(":popover-open");

  // Le menu s'ouvre du côté où il y a le plus de place.
  function placer() {
    const cadre = declencheur.getBoundingClientRect();
    hauteur = cadre.top;
    const dessous = window.innerHeight - cadre.bottom;
    const versLeBas = dessous >= Math.min(320, cadre.top);
    panneau.style.top = versLeBas ? `${cadre.bottom + 4}px` : "auto";
    panneau.style.bottom = versLeBas ? "auto" : `${window.innerHeight - cadre.top + 4}px`;
    panneau.style.maxHeight = `${Math.min(360, (versLeBas ? dessous : cadre.top) - 16)}px`;
    panneau.style.left = `${Math.max(12, Math.min(cadre.left, window.innerWidth - panneau.offsetWidth - 12))}px`;
  }

  async function ouvrir(auClavier = false) {
    clearTimeout(minuterie);
    if (ouvert()) {
      return;
    }
    // Dans une fenêtre déjà ouverte (profil), le menu doit en faire partie pour rester cliquable.
    (declencheur.closest("dialog") || document.body).appendChild(panneau);
    panneau.replaceChildren(creer("p", "participantes-note", "Chargement…"));
    panneau.showPopover();
    placer();
    try {
      const reponse = await appeler(`/api/evenements/${identifiant}/participantes`);
      panneau.replaceChildren(...contenuParticipantes(reponse, lireEtat()));
    } catch (erreur) {
      panneau.replaceChildren(creer("p", "participantes-note", erreur.message));
    }
    const premiere = panneau.querySelector("a");
    if (auClavier && premiere) {
      premiere.focus();
    }
  }

  function fermer() {
    clearTimeout(minuterie);
    if (ouvert()) {
      panneau.hidePopover();
    }
  }

  // Le menu ne suit pas la page : il se ferme si la carte s'éloigne.
  function fermerSiDefilement() {
    if (Math.abs(declencheur.getBoundingClientRect().top - hauteur) > 16) {
      fermer();
    }
  }

  function plusTard(action, delai) {
    clearTimeout(minuterie);
    minuterie = setTimeout(action, delai);
  }

  panneau.addEventListener("toggle", ({ newState }) => {
    const estOuvert = newState === "open";
    declencheur.setAttribute("aria-expanded", String(estOuvert));
    if (estOuvert) {
      window.addEventListener("scroll", fermerSiDefilement, true);
    } else {
      window.removeEventListener("scroll", fermerSiDefilement, true);
      panneau.remove();
    }
  });

  // À la souris : il suffit de passer dessus, puis d'aller dans le menu.
  [declencheur, panneau].forEach((zone) => {
    zone.addEventListener("pointerenter", ({ pointerType }) => {
      if (pointerType === "mouse") {
        plusTard(() => ouvrir(), DELAI_SURVOL);
      }
    });
    zone.addEventListener("pointerleave", ({ pointerType }) => {
      if (pointerType === "mouse") {
        plusTard(fermer, 2 * DELAI_SURVOL);
      }
    });
  });

  // Au doigt : un appui long, ou un simple toucher (le clic, qui sert aussi au clavier).
  declencheur.addEventListener("pointerdown", ({ pointerType }) => {
    if (pointerType !== "mouse") {
      plusTard(() => ouvrir(), APPUI_LONG);
    }
  });
  declencheur.addEventListener("pointercancel", () => clearTimeout(minuterie));
  declencheur.addEventListener("contextmenu", (evenement) => evenement.preventDefault());
  declencheur.addEventListener("click", ({ detail }) => ouvrir(detail === 0));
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
  const seule = creer("button", "bouton-seule");
  seule.type = "button";
  const compteur = creer("button", "compteur-filles");
  compteur.type = "button";
  const actualiser = () => {
    const n = evenement.participantes;
    const libelle = evenement.officiel ? "J'y vais" : "Je suis intéressée";
    participer.replaceChildren(icone(evenement.participe ? "check" : evenement.officiel ? "confetti" : "star"), creer("span", "", libelle));
    participer.classList.toggle("choisi", evenement.participe);
    participer.setAttribute("aria-pressed", String(evenement.participe));
    let suite = evenement.officiel
      ? (n > 1 ? " filles y vont" : " fille y va")
      : (n > 1 ? " intéressées" : " intéressée");
    if (evenement.seules) {
      suite += ` · ${evenement.seules} ${evenement.seules > 1 ? "viennent seules" : "vient seule"} aussi`;
    }
    // La flèche reste collée au dernier mot quand le texte passe à la ligne.
    const coupure = suite.lastIndexOf(" ") + 1;
    const fin = creer("span", "compteur-fin", `${suite.slice(coupure)} `);
    fin.appendChild(icone("chevron-down"));
    const texte = creer("span");
    texte.append(creer("b", "", String(n)), suite.slice(0, coupure), fin);
    compteur.replaceChildren(texte);
    seule.replaceChildren(icone(evenement.seule ? "check" : "user"), creer("span", "", "Je viens seule"));
    seule.classList.toggle("choisi", evenement.seule);
    seule.setAttribute("aria-pressed", String(evenement.seule));
  };
  const envoyer = async (action, method) => {
    participer.disabled = true;
    seule.disabled = true;
    try {
      const reponse = await appeler(`/api/evenements/${donnees.id}/${action}`, { method });
      Object.assign(evenement, reponse.evenement || reponse);
      actualiser();
    } catch (erreur) {
      afficherMessage(erreur.message);
    } finally {
      participer.disabled = false;
      seule.disabled = false;
    }
  };
  participer.addEventListener("click", () => envoyer("participation", evenement.participe ? "DELETE" : "PUT"));
  // Ne plus venir seule, c'est toujours venir : seul l'autre bouton annule.
  seule.addEventListener("click", () => (evenement.seule ? envoyer("participation", "PUT") : envoyer("seule", "PUT")));
  const actions = creer("div", "bloc-actions");
  actions.appendChild(participer);
  if (quand > new Date()) {
    actions.appendChild(seule);
  }
  pied.append(actions, compteur);
  actualiser();
  brancherParticipantes(compteur, donnees.id, () => evenement);
  bloc.appendChild(pied);
  return bloc;
}

// Le même contact à copier que sur les profils (voir _contacts.html).
function ligneContact({ libelle, icone: nomIcone, valeur }) {
  const liste = creer("ul", "contacts-liste");
  const ligne = creer("li", "contact");
  const texte = creer("span", "contact-texte");
  texte.append(creer("small", "", libelle), creer("b", "", valeur));
  const copie = creer("button", "contact-copier");
  copie.type = "button";
  copie.dataset.copier = valeur;
  copie.setAttribute("aria-label", `Copier : ${libelle}`);
  copie.append(icone("copy"), creer("span", "", "Copier"));
  ligne.append(icone(nomIcone), texte, copie);
  liste.appendChild(ligne);
  return liste;
}

function blocContact(contact, phrase) {
  const bloc = creer("div", "bloc-contact");
  const texte = creer("div", "bloc-infos");
  texte.append(lienProfil(contact, "auteur", contact.auteur), creer("p", "meta", phrase));
  bloc.append(lienAvatar(contact), texte);
  const boutons = creer("div", "bloc-pied");
  if (contact.moyen) {
    bloc.appendChild(ligneContact(contact.moyen));
    if (contact.moyen.numero) {
      [["phone", "Appeler", "tel"], ["message", "SMS", "sms"]].forEach(([nomIcone, libelle, protocole]) => {
        const lien = creer("a", "bouton-principal");
        lien.href = `${protocole}:${contact.moyen.numero}`;
        lien.append(icone(nomIcone), creer("span", "", libelle));
        boutons.appendChild(lien);
      });
    }
  }
  boutons.appendChild(lienProfil(contact, "bouton-discret", "Voir son profil"));
  bloc.appendChild(boutons);
  return bloc;
}

function expliquerAide(donnees) {
  if (donnees.entraide.besoin) {
    return "En confirmant, vous voyez le nom et le contact l'une de l'autre, pour vous retrouver tout de suite.";
  }
  if (donnees.anonyme) {
    return "Elle verra ton nom, ton message et ce contact. Sa demande est anonyme : tu sauras qui elle est si elle te dit oui.";
  }
  return "Elle verra ton nom, ton message et ce contact. Si elle te dit oui, tu reçois le sien.";
}

function proposerAide(donnees, apres) {
  const urgent = Boolean(donnees.entraide.besoin);
  ouvrirFeuilleContact((corps, fermer, demanderContact) => {
    corps.append(
      creer("p", "feuille-titre", `Aider : ${donnees.entraide.titre}`),
      creer("p", "feuille-note", expliquerAide(donnees))
    );
    const message = champFeuille(corps, urgent ? "Un petit mot (facultatif)" : "Ton message", "textarea", {
      rows: 3, maxLength: 300, placeholder: urgent ? "J'en ai ! Je suis près de l'entrée, pull vert." : "J'en ai un, je peux te le prêter samedi.",
    });
    const lireContact = demanderContact("Où peut-elle te joindre ?");
    corps.appendChild(creer("p", "feuille-note", "Elle seule verra ce contact."));
    validerFeuille(corps, urgent ? "Je peux aider" : "Envoyer", async () => {
      const reponse = await envoyerJson(`/api/entraide/${donnees.id}/aides`, { message: message.value, contact: lireContact() });
      fermer();
      afficherMessage(urgent ? "Merci ! Tu peux maintenant la contacter." : "Merci ! La cloche te préviendra si elle dit oui.");
      donnees.entraide.contact = reponse.contact;
      donnees.entraide.aidee_par_moi = true;
      apres();
    });
  });
}

function versCoupsDeMain(classe, nomIcone, libelle, suite) {
  const lien = creer("a", classe);
  lien.href = `/entraide/coups-de-main?onglet=${suite}`;
  lien.append(icone(nomIcone), creer("span", "", libelle));
  return lien;
}

function boutonsEntraide(donnees, apres) {
  const { entraide } = donnees;
  const pied = creer("div", "bloc-pied");
  if (entraide.resolue) {
    pied.appendChild(creer("span", "etiquette regle", "C'est réglé"));
    return pied;
  }
  if (donnees.a_moi) {
    if (entraide.aides) {
      pied.appendChild(versCoupsDeMain("bouton-principal", "message-heart", `Voir les réponses (${entraide.aides})`, `recues#demande-${donnees.id}`));
    } else {
      pied.appendChild(creer("span", "meta", "Pas encore de réponse"));
    }
    const regler = creer("button", "bouton-discret", "C'est réglé");
    regler.type = "button";
    const marquerReglee = async () => {
      try {
        await appeler(`/api/entraide/${donnees.id}/resolue`, { method: "PUT" });
        entraide.resolue = true;
        apres();
      } catch (erreur) {
        afficherMessage(erreur.message);
      }
    };
    regler.addEventListener("click", () => {
      if (entraide.aides) {
        confirmer("C'est réglé ? On prévient celles qui ont proposé leur aide.", "Oui, c'est réglé", marquerReglee);
      } else {
        marquerReglee();
      }
    });
    pied.appendChild(regler);
    return pied;
  }
  if (entraide.contact) {
    return blocContact(entraide.contact, entraide.besoin ? entraide.contact.ecole : "Elle a dit oui à ton aide");
  }
  if (entraide.aidee_par_moi) {
    pied.appendChild(versCoupsDeMain("bouton-principal choisi", "check", "Aide proposée", "donnees"));
    return pied;
  }
  const aider = creer("button", "bouton-principal");
  aider.type = "button";
  aider.append(icone("heart-handshake"), creer("span", "", "Je peux aider"));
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

  if (donnees.photos.length) {
    article.appendChild(blocPhotos(donnees.photos));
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
