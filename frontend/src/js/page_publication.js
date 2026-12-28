const emplacement = document.getElementById("publication");

appeler(`${adresseApi}/${emplacement.dataset.identifiant}`)
  .then((donnees) => {
    emplacement.replaceChildren(carte(donnees, () => {
      window.location.href = "/accueil";
    }));
  })
  .catch((erreur) => {
    emplacement.replaceChildren(creer("p", "etat-fil", erreur.message));
  });
