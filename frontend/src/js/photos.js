// Photos qui décrivent une personne : choix du fichier, légende, envoi.
const album = document.getElementById("album");
const etatAlbum = document.getElementById("etat");

function proposerLegende(photo, idee) {
  const adresse = URL.createObjectURL(photo);
  ouvrirFeuille((corps) => {
    const image = creer("img", "apercu-photo");
    image.src = adresse;
    image.alt = "";
    corps.append(creer("p", "feuille-titre", "Ajouter cette photo"), image);
    const legende = champFeuille(corps, "Une petite légende (facultatif)", "input", {
      type: "text", maxLength: Number(album.dataset.longueur), placeholder: idee, autocomplete: "off",
    });
    validerFeuille(corps, "Ajouter", async () => {
      const donnees = new FormData();
      donnees.append("photo", photo, "photo.jpg");
      donnees.append("legende", legende.value);
      await appeler("/api/photos-profil", { method: "POST", body: donnees });
      window.location.reload();
    });
  });
}

album.querySelectorAll("input[type=file]").forEach((champ) => {
  champ.addEventListener("change", async () => {
    if (!champ.files.length) {
      return;
    }
    etatAlbum.textContent = "";
    try {
      proposerLegende(await reduirePhoto(champ.files[0]), champ.dataset.idee);
    } catch (erreur) {
      etatAlbum.textContent = "Ce fichier n'est pas une image lisible. Essaie en JPEG ou PNG.";
    }
    champ.value = "";
  });
});

album.querySelectorAll("[data-retirer-photo]").forEach((bouton) => {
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
