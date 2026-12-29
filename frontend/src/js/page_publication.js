const emplacement = document.getElementById("publication");

appeler(`${adresseApi}/${emplacement.dataset.identifiant}`)
  .then((donnees) => {
    emplacement.replaceChildren(carte(donnees, () => {
      window.location.href = "/fil";
    }));
  })
  .catch((erreur) => {
    emplacement.replaceChildren(creer("p", "etat-fil", erreur.message));
  });

// Déjà sur la publication, et la cloche en montre une autre réponse.
window.addEventListener("hashchange", () => window.location.reload());
