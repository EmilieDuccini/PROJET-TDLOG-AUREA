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

function afficherMessage(texte) {
  document.querySelectorAll(".toast").forEach((ancien) => ancien.remove());
  const message = creer("div", "toast", texte);
  message.setAttribute("role", "status");
  document.body.appendChild(message);
  window.setTimeout(() => message.remove(), 3200);
}

async function copier(texte) {
  if (navigator.clipboard) {
    await navigator.clipboard.writeText(texte);
    return;
  }
  // Sans https (téléphone sur le Wi-Fi local), le navigateur n'offre que l'ancienne méthode.
  const zone = creer("textarea");
  zone.value = texte;
  zone.style.position = "fixed";
  zone.style.opacity = "0";
  document.body.appendChild(zone);
  zone.select();
  const copie = document.execCommand("copy");
  zone.remove();
  if (!copie) {
    throw new Error("copie");
  }
}

document.addEventListener("click", async (evenement) => {
  const boutonCopier = evenement.target.closest("[data-copier]");
  if (!boutonCopier) {
    return;
  }
  const texte = boutonCopier.dataset.copier;
  const libelle = boutonCopier.querySelector("span");
  try {
    await copier(texte);
    libelle.textContent = "Copié !";
    window.setTimeout(() => {
      libelle.textContent = "Copier";
    }, 1800);
    afficherMessage(`Copié : ${texte}`);
  } catch (erreur) {
    afficherMessage("La copie n'a pas marché. Sélectionne le texte pour le copier.");
  }
});

function ouvrirFeuille(construire) {
  const dialogue = creer("dialog", "feuille");
  const corps = creer("div", "feuille-corps");
  corps.tabIndex = -1;
  corps.setAttribute("autofocus", "");
  dialogue.append(creer("div", "feuille-poignee"), corps);
  document.body.appendChild(dialogue);
  const fermer = () => {
    dialogue.classList.add("ferme");
    window.setTimeout(() => {
      dialogue.close();
      dialogue.remove();
    }, 220);
  };
  dialogue.addEventListener("click", (evenement) => {
    if (evenement.target === dialogue) {
      fermer();
    }
  });
  dialogue.addEventListener("cancel", (evenement) => {
    evenement.preventDefault();
    fermer();
  });
  construire(corps, fermer);
  dialogue.showModal();
}

function optionFeuille(nomIcone, texte, action, danger) {
  const option = creer("button", danger ? "option-feuille danger" : "option-feuille");
  option.type = "button";
  option.append(icone(nomIcone), creer("span", "", texte));
  option.addEventListener("click", action);
  return option;
}

function lienProfil(donnees, classe, texte) {
  const lien = creer(donnees.profil ? "a" : "span", classe, texte);
  if (donnees.profil) {
    lien.href = donnees.profil;
  }
  return lien;
}

function lienAvatar(donnees) {
  const lien = lienProfil(donnees, "avatar", donnees.photo_profil ? "" : donnees.initiales);
  if (donnees.photo_profil) {
    const image = creer("img");
    image.src = donnees.photo_profil;
    image.alt = "";
    lien.appendChild(image);
  }
  lien.setAttribute("aria-hidden", "true");
  lien.tabIndex = -1;
  return lien;
}

async function appeler(adresse, options) {
  const reponse = await fetch(adresse, options);
  if (reponse.status === 401) {
    window.location.href = "/connexion";
  }
  if (!reponse.ok) {
    const details = await reponse.json().catch(() => ({}));
    const erreur = new Error(details.erreur || "Une erreur est survenue. Réessaie.");
    erreur.statut = reponse.status;
    throw erreur;
  }
  return reponse.json();
}

function envoyerJson(adresse, donnees, methode = "POST") {
  return appeler(adresse, {
    method: methode,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(donnees),
  });
}

// Feuille « tout le monde ou mes amies », commune aux contacts, aux publications et aux vêtements.
function proposerVisibilite({ titre, actuel, enregistrer }) {
  ouvrirFeuille((corps, fermer) => {
    corps.appendChild(creer("p", "feuille-titre", titre));
    [["toutes", "world", "Tout le monde"], ["amies", "lock", "Seulement mes amies"]].forEach(([choix, nomIcone, libelle]) => {
      const option = optionFeuille(nomIcone, libelle, async () => {
        try {
          if (choix !== actuel) {
            await enregistrer(choix);
          }
          fermer();
        } catch (erreur) {
          afficherMessage(erreur.message);
        }
      });
      option.setAttribute("aria-pressed", String(choix === actuel));
      if (choix === actuel) {
        option.appendChild(icone("check"));
      }
      corps.appendChild(option);
    });
  });
}

function champFeuille(corps, libelle, balise, proprietes) {
  const etiquette = creer("label", "champ-feuille");
  const champ = creer(balise, "champ-texte");
  Object.assign(champ, proprietes);
  etiquette.append(creer("span", "", libelle), champ);
  corps.appendChild(etiquette);
  return champ;
}

// Où me joindre : un de mes contacts, ou un autre qui ne sera donné qu'à elle.
// Renvoie la fonction qui lit le choix au moment de valider.
function champContact(corps, libelle, { contacts, types, longueur }) {
  const choix = champFeuille(corps, libelle, "select", {});
  choix.append(
    ...contacts.map((contact, rang) => new Option(`${contact.libelle} : ${contact.valeur}`, rang)),
    new Option("Un autre contact…", "nouveau")
  );
  const type = champFeuille(corps, "Sur quoi ?", "select", {});
  type.append(...types.map(({ code, libelle: nom }) => new Option(nom, code)));
  const valeur = champFeuille(corps, "Ton numéro, ton pseudo ou ton adresse", "input", {
    type: "text", maxLength: longueur, autocomplete: "off", autocapitalize: "none",
  });
  const actualiser = () => {
    const nouveau = choix.value === "nouveau";
    type.parentElement.hidden = !nouveau;
    valeur.parentElement.hidden = !nouveau;
    valeur.placeholder = types[type.selectedIndex].exemple;
  };
  choix.addEventListener("change", actualiser);
  type.addEventListener("change", actualiser);
  actualiser();
  return () => {
    if (choix.value === "nouveau") {
      return { type: type.value, valeur: valeur.value };
    }
    const contact = contacts[choix.value];
    return { type: contact.type, valeur: contact.valeur };
  };
}

// Une feuille qui demande un contact : on charge les miens avant de l'ouvrir.
async function ouvrirFeuilleContact(construire) {
  try {
    const mesContacts = await appeler("/api/contacts");
    if (!document.querySelector("dialog.feuille")) {
      ouvrirFeuille((corps, fermer) => construire(corps, fermer, (libelle) => champContact(corps, libelle, mesContacts)));
    }
  } catch (erreur) {
    afficherMessage(erreur.message);
  }
}

function validerFeuille(corps, libelle, action) {
  const etat = creer("p", "etat-erreur");
  etat.setAttribute("role", "status");
  const valider = creer("button", "bouton-principal", libelle);
  valider.type = "button";
  valider.addEventListener("click", async () => {
    valider.disabled = true;
    etat.textContent = "";
    try {
      await action();
    } catch (erreur) {
      etat.textContent = erreur.message;
      valider.disabled = false;
    }
  });
  corps.append(etat, valider);
}

function confirmer(question, libelle, action) {
  ouvrirFeuille((corps, fermer) => {
    corps.append(
      creer("p", "feuille-titre", question),
      optionFeuille("check", libelle, () => {
        fermer();
        action();
      }, true),
      optionFeuille("x", "Annuler", fermer)
    );
  });
}

async function reduirePhoto(fichier, coteMax = 1080) {
  const adresse = URL.createObjectURL(fichier);
  try {
    const image = new Image();
    image.src = adresse;
    await image.decode();
    const echelle = Math.min(1, coteMax / Math.max(image.naturalWidth, image.naturalHeight));
    const toile = creer("canvas");
    toile.width = Math.round(image.naturalWidth * echelle);
    toile.height = Math.round(image.naturalHeight * echelle);
    const dessin = toile.getContext("2d");
    dessin.fillStyle = "#fff";
    dessin.fillRect(0, 0, toile.width, toile.height);
    dessin.drawImage(image, 0, 0, toile.width, toile.height);
    return await new Promise((resolve, reject) => {
      toile.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("conversion"))), "image/jpeg", 0.86);
    });
  } finally {
    URL.revokeObjectURL(adresse);
  }
}

function dessinVetement(categorie) {
  const petits = ["chapeau", "sac", "accessoire", "chaussures", "sport"];
  const espace = "http://www.w3.org/2000/svg";
  const dessin = document.createElementNS(espace, "svg");
  dessin.setAttribute("aria-hidden", "true");
  dessin.setAttribute("viewBox", petits.includes(categorie) ? "0 0 120 92" : "0 0 120 200");
  const forme = document.createElementNS(espace, "use");
  forme.setAttribute("href", `/static/assets/vetements.svg#${categorie}`);
  dessin.appendChild(forme);
  return dessin;
}

function carteVetement(donnees) {
  const lien = creer("a", donnees.disponible ? "carte-vetement" : "carte-vetement pris");
  lien.href = donnees.adresse;
  const cadre = creer("div", "carte-vetement-image");
  if (donnees.photo) {
    const image = creer("img");
    image.src = donnees.photo;
    image.alt = "";
    image.loading = "lazy";
    cadre.appendChild(image);
  } else {
    cadre.appendChild(dessinVetement(donnees.categorie));
  }
  const etiquette = donnees.disponible ? (donnees.mode === "don" ? "Don" : "Prêt") : "Réservé";
  cadre.appendChild(creer("span", `etiquette ${donnees.disponible ? donnees.mode : "pris"}`, etiquette));
  if (donnees.reservee) {
    const verrou = creer("span", "carte-verrou");
    verrou.title = "Réservé aux amies";
    verrou.appendChild(icone("lock"));
    cadre.appendChild(verrou);
  }
  lien.append(
    cadre,
    creer("b", "carte-vetement-titre", donnees.titre),
    creer("span", "meta", `${donnees.taille} · ${donnees.lieu}`)
  );
  return lien;
}

// ---------- La flèche « Revenir en arrière » ----------

// Pages où revenir n'aurait pas de sens : on vient de se connecter ou d'envoyer un formulaire.
const SANS_RETOUR = ["/connexion", "/inscription", "/publier", "/garde-robe/ajouter"];

function peutRevenir() {
  if (!document.referrer || window.history.length < 2) {
    return false;
  }
  const { origin, pathname } = new URL(document.referrer);
  return origin === window.location.origin && !SANS_RETOUR.includes(pathname);
}

// On retourne sur la page d'où l'on vient, là où on l'avait laissée. Si on est arrivée
// directement ici (lien partagé, nouvel onglet), le lien mène à la page qui contient celle-ci.
document.querySelectorAll("[data-revenir]").forEach((lien) => {
  lien.addEventListener("click", (evenement) => {
    if (peutRevenir()) {
      evenement.preventDefault();
      window.history.back();
    }
  });
});
