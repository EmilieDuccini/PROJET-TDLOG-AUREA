// Demander un coup de main discrètement. Commun à la roue de l'Entraide et à la page d'accueil.
// Le bouton porte data-besoin, data-libelle et data-info.
function demanderBesoin(besoin, monCampus, apres) {
  ouvrirFeuilleContact((corps, fermer, demanderContact) => {
    corps.append(
      creer("p", "feuille-titre", besoin.dataset.libelle),
      creer("p", "feuille-note", "Tout le monde voit une demande anonyme. Seule celle qui répond « Je peux aider » voit ton nom et ton contact. La demande disparaît au bout de 24 h."),
      creer("p", "feuille-info", besoin.dataset.info)
    );
    const campus = champFeuille(corps, "Ton campus", "input", {
      type: "text", maxLength: 80, value: monCampus,
    });
    campus.setAttribute("list", "liste-campus");
    const lireContact = demanderContact("Où peut-elle te joindre ?");
    validerFeuille(corps, "Demander discrètement", async () => {
      await envoyerJson("/api/entraide/urgences", {
        besoin: besoin.dataset.besoin, campus: campus.value, contact: lireContact(),
      });
      fermer();
      apres();
    });
  });
}
