const onglets = document.querySelectorAll(".onglet");
const panneaux = document.querySelectorAll(".panneau");

function afficher(idPanneau) {
  onglets.forEach((onglet) => {
    const actif = onglet.dataset.cible === idPanneau;
    onglet.classList.toggle("actif", actif);
    onglet.setAttribute("aria-selected", actif ? "true" : "false");
  });
  panneaux.forEach((panneau) => {
    panneau.hidden = panneau.id !== idPanneau;
  });
}

onglets.forEach((onglet) => {
  onglet.addEventListener("click", () => afficher(onglet.dataset.cible));
});

const boutonFermer = document.getElementById("fermer-profil");

if (boutonFermer) {
  boutonFermer.addEventListener("click", (evenement) => {
    if (document.referrer.startsWith(`${window.location.origin}/`) && window.history.length > 1) {
      evenement.preventDefault();
      window.history.back();
    }
  });
}

// Moyens de contact : ajouter, retirer (copier est dans commun.js)
document.querySelectorAll("[data-supprimer-contact]").forEach((boutonRetirer) => {
  boutonRetirer.addEventListener("click", () => {
    confirmer("Retirer ce contact de ton profil ?", "Retirer", async () => {
      try {
        await appeler(`/api/contacts/${boutonRetirer.dataset.supprimerContact}`, { method: "DELETE" });
        window.location.reload();
      } catch (erreur) {
        afficherMessage(erreur.message);
      }
    });
  });
});

const boutonContact = document.getElementById("ajouter-contact");

if (boutonContact) {
  const types = JSON.parse(boutonContact.dataset.types);
  boutonContact.addEventListener("click", () => ouvrirFeuille((corps) => {
    corps.append(
      creer("p", "feuille-titre", "Ajouter un moyen de contact"),
      creer("p", "feuille-note", "Toutes les personnes inscrites pourront le voir et le copier.")
    );
    const choix = champFeuille(corps, "Où te joindre ?", "select", {});
    choix.append(...types.map((type) => new Option(type.libelle, type.code)));
    const valeur = champFeuille(corps, "Ton numéro, ton pseudo ou ton adresse", "input", {
      type: "text", maxLength: Number(boutonContact.dataset.longueur), autocomplete: "off", autocapitalize: "none",
    });
    const montrerExemple = () => {
      valeur.placeholder = types[choix.selectedIndex].exemple;
    };
    choix.addEventListener("change", montrerExemple);
    montrerExemple();
    validerFeuille(corps, "Ajouter", async () => {
      await envoyerJson("/api/contacts", { type: choix.value, valeur: valeur.value });
      window.location.reload();
    });
  }));
}

// Ouvrir une publication en entier depuis la grille
const fenetre = document.getElementById("fenetre");
const contenuFenetre = document.getElementById("contenu-fenetre");

async function ouvrirPublication(identifiant) {
  try {
    const donnees = await appeler(`${adresseApi}/${identifiant}`);
    contenuFenetre.replaceChildren(carte(donnees, () => window.location.reload()));
    fenetre.showModal();
  } catch (erreur) {
    afficherMessage("Impossible d'ouvrir cette publication. Réessaie.");
  }
}

document.querySelectorAll("[data-publication]").forEach((tuile) => {
  tuile.addEventListener("click", () => ouvrirPublication(tuile.dataset.publication));
});

document.getElementById("fermer-fenetre").addEventListener("click", () => fenetre.close());
fenetre.addEventListener("click", (evenement) => {
  if (evenement.target === fenetre) {
    fenetre.close();
  }
});

// Photo de profil : recadrée en carré et convertie en JPEG dans le navigateur.
// Cela allège le fichier et supprime ses métadonnées (dont la position GPS).
const COTE_PHOTO = 512;
const zonePhoto = document.getElementById("profil-photo");

async function preparerPhoto(fichier) {
  const adresse = URL.createObjectURL(fichier);
  try {
    const image = new Image();
    image.src = adresse;
    await image.decode();
    const cote = Math.min(image.naturalWidth, image.naturalHeight);
    const toile = document.createElement("canvas");
    toile.width = COTE_PHOTO;
    toile.height = COTE_PHOTO;
    const dessin = toile.getContext("2d");
    dessin.fillStyle = "#fff";
    dessin.fillRect(0, 0, COTE_PHOTO, COTE_PHOTO);
    dessin.drawImage(
      image,
      (image.naturalWidth - cote) / 2, (image.naturalHeight - cote) / 2, cote, cote,
      0, 0, COTE_PHOTO, COTE_PHOTO
    );
    return await new Promise((resolve, reject) => {
      toile.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("conversion"))), "image/jpeg", 0.88);
    });
  } finally {
    URL.revokeObjectURL(adresse);
  }
}

if (zonePhoto) {
  const etatPhoto = document.getElementById("etat-photo");
  const choix = document.getElementById("photo");
  const retirer = document.getElementById("retirer-photo");

  choix.addEventListener("change", async () => {
    if (!choix.files.length) {
      return;
    }
    etatPhoto.textContent = "Envoi de la photo…";
    let photo;
    try {
      photo = await preparerPhoto(choix.files[0]);
    } catch (erreur) {
      etatPhoto.textContent = "Ce fichier n'est pas une image lisible. Essaie en JPEG ou PNG.";
      choix.value = "";
      return;
    }
    try {
      const corps = new FormData();
      corps.append("photo", photo, "photo.jpg");
      await appeler(zonePhoto.dataset.api, { method: "POST", body: corps });
      window.location.reload();
    } catch (erreur) {
      etatPhoto.textContent = "La photo n'a pas pu être enregistrée. Réessaie.";
      choix.value = "";
    }
  });

  if (retirer) {
    retirer.addEventListener("click", async () => {
      try {
        await appeler(zonePhoto.dataset.api, { method: "DELETE" });
        window.location.reload();
      } catch (erreur) {
        etatPhoto.textContent = "La photo n'a pas pu être retirée. Réessaie.";
      }
    });
  }
}

const boutonOptions = document.getElementById("profil-options");

if (boutonOptions) {
  boutonOptions.addEventListener("click", () => {
    const { identifiant, nom } = boutonOptions.dataset;
    ouvrirFeuille((corps, fermer) => {
      const active = boutonOptions.dataset.sourdine === "oui";
      const libelle = active ? `Retirer la sourdine de ${nom}` : `Mettre ${nom} en sourdine`;
      corps.appendChild(optionFeuille(active ? "volume" : "volume-off", libelle, async () => {
        try {
          await appeler(`/api/utilisatrices/${identifiant}/sourdine`, { method: active ? "DELETE" : "PUT" });
          boutonOptions.dataset.sourdine = active ? "non" : "oui";
          fermer();
          afficherMessage(active ? `Les publications de ${nom} réapparaîtront.` : `Tu ne verras plus les publications de ${nom}.`);
        } catch (erreur) {
          afficherMessage("L'action a échoué. Réessaie.");
        }
      }));
      corps.appendChild(optionFeuille("x", "Annuler", fermer));
    });
  });
}

const grilleVetements = document.getElementById("grille-vetements");

if (grilleVetements) {
  const vetements = JSON.parse(grilleVetements.dataset.vetements);
  const teteVetements = document.getElementById("vetements");
  const titreVetements = document.getElementById("vetements-titre");
  const toutVoir = document.getElementById("tout-voir");

  const montrer = (categorie, libelle) => {
    const choisis = vetements.filter((vetement) => !categorie || vetement.categorie === categorie);
    grilleVetements.replaceChildren(...choisis.map(carteVetement));
    titreVetements.textContent = libelle;
    toutVoir.hidden = !categorie;
  };

  document.querySelectorAll("#armoire .piece, #legende-armoire").forEach((lien) => {
    lien.addEventListener("click", (evenement) => {
      evenement.preventDefault();
      const piece = lien.classList.contains("piece") ? lien : document.querySelector(".piece.choisie");
      if (piece) {
        montrer(piece.dataset.categorie, piece.dataset.libelle);
        teteVetements.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
  });
  toutVoir.addEventListener("click", () => montrer(null, "Tous les vêtements"));
  montrer(null, "Tous les vêtements");
}

if (["#garde-robe", "#interets"].includes(window.location.hash)) {
  afficher(`panneau-${window.location.hash.slice(1)}`);
  document.querySelector(".onglets").scrollIntoView();
}

// Profil ouvert depuis Rencontres : on peut choisir sans revenir à la pile
const choixProfil = document.getElementById("choix-profil");

if (choixProfil) {
  const { identifiant, retour } = choixProfil.dataset;
  const boutonsChoix = choixProfil.querySelectorAll("button");
  boutonsChoix.forEach((boutonChoix) => {
    boutonChoix.addEventListener("click", async () => {
      boutonsChoix.forEach((autre) => {
        autre.disabled = true;
      });
      try {
        const reponse = await envoyerChoix(identifiant, boutonChoix.dataset.choix);
        if (reponse.amies) {
          await feterAmitie(reponse);
        } else if (boutonChoix.dataset.choix === "amie") {
          const cadre = boutonChoix.getBoundingClientRect();
          etincelles(document.body, cadre.left + cadre.width / 2, cadre.top);
          afficherMessage("C'est envoyé. Elle saura que tu aimerais devenir son amie.");
          await new Promise((suite) => window.setTimeout(suite, 1300));
        }
        window.location.href = retour;
      } catch (erreur) {
        afficherMessage(erreur.message);
        boutonsChoix.forEach((autre) => {
          autre.disabled = false;
        });
      }
    });
  });
}
