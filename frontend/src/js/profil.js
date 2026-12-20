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
