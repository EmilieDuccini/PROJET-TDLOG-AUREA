// Photos qui décrivent une personne : choix des fichiers d'un type, légendes, envoi.
const albums = document.getElementById("albums");

function proposerLegendes(photos, { type, titre }, avertissement) {
  ouvrirFeuille((corps) => {
    corps.append(creer("p", "feuille-titre", photos.length > 1 ? `Ajouter ces ${photos.length} photos` : "Ajouter cette photo"));
    if (avertissement) {
      corps.append(creer("p", "feuille-note", avertissement));
    }
    const legendes = photos.map((photo, rang) => {
      const image = creer("img");
      image.src = URL.createObjectURL(photo);
      image.alt = photos.length > 1 ? `Photo ${rang + 1}` : "";
      const champ = champFeuille(corps, "Une petite légende (facultatif)", "input", {
        type: "text", maxLength: Number(albums.dataset.longueur), placeholder: titre, autocomplete: "off",
      });
      champ.parentElement.classList.add("photo-a-legender");
      champ.parentElement.prepend(image);
      return champ;
    });
    validerFeuille(corps, "Ajouter", async () => {
      const donnees = new FormData();
      donnees.append("type", type);
      photos.forEach((photo, rang) => {
        donnees.append("photo", photo, "photo.jpg");
        donnees.append("legende", legendes[rang].value);
      });
      await appeler("/api/photos-profil", { method: "POST", body: donnees });
      window.location.reload();
    });
  });
}

albums.querySelectorAll("input[type=file]").forEach((champ) => {
  champ.addEventListener("change", async () => {
    const places = Number(champ.dataset.places);
    const fichiers = [...champ.files];
    champ.value = "";
    if (!fichiers.length) {
      return;
    }
    const messages = [];
    if (fichiers.length > places) {
      messages.push(places > 1
        ? `Il reste ${places} places dans « ${champ.dataset.titre} » : les dernières photos n'ont pas été prises.`
        : `Il reste une place dans « ${champ.dataset.titre} » : seule la première photo a été prise.`);
    }
    const photos = [];
    for (const fichier of fichiers.slice(0, places)) {
      try {
        photos.push(await reduirePhoto(fichier));
      } catch (erreur) {
        messages.push(`« ${fichier.name} » n'est pas une image lisible. Essaie en JPEG ou PNG.`);
      }
    }
    if (photos.length) {
      proposerLegendes(photos, champ.dataset, messages.join(" "));
    } else {
      afficherMessage(messages.join(" "));
    }
  });
});

albums.querySelectorAll("[data-retirer-photo]").forEach((bouton) => {
  bouton.addEventListener("click", () => {
    confirmer("Retirer cette photo ?", "Retirer", async () => {
      try {
        await appeler(`/api/photos-profil/${bouton.dataset.retirerPhoto}`, { method: "DELETE" });
        window.location.reload();
      } catch (erreur) {
        afficherMessage(erreur.message);
      }
    });
  });
});
