// « Oui, merci ! » : elle donne son contact à son tour. Les autres boutons sont gérés dans vetement.js.
document.querySelectorAll("[data-accepter]").forEach((boutonOui) => {
  const { accepter, prenom, anonyme } = boutonOui.dataset;
  boutonOui.addEventListener("click", () => ouvrirFeuilleContact((corps, fermer, demanderContact) => {
    corps.append(
      creer("p", "feuille-titre", `Dire oui à ${prenom}`),
      creer("p", "feuille-note", anonyme === undefined
        ? "La cloche la prévient, et elle reçoit ce contact pour vous organiser."
        : "Ta demande est anonyme : en lui disant oui, elle verra ton nom et ce contact. Elle seule.")
    );
    const lireContact = demanderContact("Où peut-elle te joindre ?");
    validerFeuille(corps, "Oui, merci !", async () => {
      await envoyerJson(accepter, { contact: lireContact() });
      window.location.reload();
    });
  }));
});
