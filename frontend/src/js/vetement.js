async function executer(adresse, methode, apres) {
  try {
    await appeler(adresse, { method: methode });
    if (apres) {
      window.location.href = apres;
    } else {
      window.location.reload();
    }
  } catch (erreur) {
    afficherMessage(erreur.message);
  }
}

document.querySelectorAll("[data-action]").forEach((element) => {
  element.addEventListener("click", () => {
    const { action, methode = "POST", question, confirmation, apres } = element.dataset;
    if (question) {
      confirmer(question, confirmation, () => executer(action, methode, apres));
    } else {
      executer(action, methode, apres);
    }
  });
});

const emprunter = document.getElementById("emprunter");

if (emprunter) {
  emprunter.addEventListener("click", () => {
    ouvrirFeuille((corps, fermer) => {
      corps.append(
        creer("p", "feuille-titre", "Demander à emprunter"),
        creer("p", "feuille-note", "Elle a trois jours pour te répondre.")
      );
      const jour = champFeuille(corps, "Date souhaitée", "input", {
        type: "date", min: emprunter.dataset.aujourdhui,
      });
      const message = champFeuille(corps, "Un petit mot (facultatif)", "textarea", {
        rows: 3, maxLength: Number(emprunter.dataset.longueur), placeholder: "C'est pour le gala de samedi…",
      });
      validerFeuille(corps, "Envoyer ma demande", async () => {
        await envoyerJson(emprunter.dataset.adresse, { date: jour.value, message: message.value });
        fermer();
        window.location.reload();
      });
    });
  });
}

const boutonVisibilite = document.getElementById("visibilite");

if (boutonVisibilite) {
  boutonVisibilite.addEventListener("click", () => proposerVisibilite({
    titre: "Qui peut voir ce vêtement ?",
    actuel: boutonVisibilite.dataset.actuel,
    note: boutonVisibilite.dataset.prive === "oui" ? "Ton compte est privé : pour l'instant, seules tes amies le voient, quel que soit ton choix ici." : "",
    enregistrer: async (visibilite) => {
      await envoyerJson(boutonVisibilite.dataset.adresse, { visibilite }, "PUT");
      window.location.reload();
    },
  }));
}

const onglets = document.querySelectorAll(".onglet");

onglets.forEach((onglet) => {
  onglet.addEventListener("click", () => {
    onglets.forEach((autre) => {
      const actif = autre === onglet;
      autre.classList.toggle("actif", actif);
      autre.setAttribute("aria-selected", String(actif));
      document.getElementById(autre.dataset.cible).hidden = !actif;
    });
  });
});
