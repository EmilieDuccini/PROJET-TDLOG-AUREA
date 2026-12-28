const roue = document.getElementById("roue");
const urgences = document.getElementById("urgences");
const zoneUrgences = document.getElementById("zone-urgences");

let angle = 0;
let prise = null;
let aTourne = false;

function angleDe(evenement) {
  const cadre = roue.getBoundingClientRect();
  const x = evenement.clientX - cadre.left - cadre.width / 2;
  const y = evenement.clientY - cadre.top - cadre.height / 2;
  return (Math.atan2(y, x) * 180) / Math.PI;
}

roue.addEventListener("pointerdown", (evenement) => {
  prise = { depart: angleDe(evenement), angle };
  aTourne = false;
});

window.addEventListener("pointermove", (evenement) => {
  if (!prise) {
    return;
  }
  let ecart = angleDe(evenement) - prise.depart;
  ecart = ((ecart + 540) % 360) - 180;
  if (Math.abs(ecart) > 5) {
    aTourne = true;
    roue.classList.add("en-main");
  }
  if (aTourne) {
    angle = prise.angle + ecart;
    roue.style.setProperty("--rotation", `${angle}deg`);
  }
});

function lacher() {
  if (!prise) {
    return;
  }
  prise = null;
  roue.classList.remove("en-main");
  if (aTourne) {
    const pas = 360 / roue.querySelectorAll(".besoin").length;
    angle = Math.round(angle / pas) * pas;
    roue.style.setProperty("--rotation", `${angle}deg`);
    window.setTimeout(() => {
      aTourne = false;
    }, 0);
  }
}

window.addEventListener("pointerup", lacher);
window.addEventListener("pointercancel", lacher);

function demander(besoin) {
  ouvrirFeuille((corps, fermer) => {
    corps.append(
      creer("p", "feuille-titre", besoin.dataset.libelle),
      creer("p", "feuille-note", "Tout le monde voit une demande anonyme. Seule une personne qui répond « Je peux aider » voit ton profil, et ton numéro si tu l'as ajouté. La demande disparaît au bout de 24 h."),
      creer("p", "feuille-info", besoin.dataset.info)
    );
    const campus = champFeuille(corps, "Ton campus", "input", {
      type: "text", maxLength: 80, value: roue.dataset.campus,
    });
    campus.setAttribute("list", "liste-campus");
    validerFeuille(corps, "Demander discrètement", async () => {
      await envoyerJson("/api/entraide/urgences", {
        besoin: besoin.dataset.besoin, campus: campus.value,
      });
      fermer();
      afficherMessage("C'est demandé. Reviens ici pour voir les réponses.");
      chargerUrgences();
    });
  });
}

roue.querySelectorAll(".besoin").forEach((besoin) => {
  besoin.addEventListener("click", () => {
    if (!aTourne) {
      demander(besoin);
    }
  });
});

function ligneUrgence(donnees) {
  const { entraide } = donnees;
  const ligne = creer("article", "urgence");
  const modele = roue.querySelector(`[data-besoin="${entraide.besoin}"]`);
  const rond = creer("div", "urgence-icone");
  rond.appendChild(icone(modele.dataset.icone));
  const texte = creer("div", "urgence-texte");
  texte.append(
    creer("b", "", entraide.titre),
    creer("p", "", `Campus : ${entraide.lieu}`),
    creer("span", "meta", [donnees.a_moi ? "Ta demande" : "Anonyme", depuis(donnees.date)].join(" · "))
  );
  let pied = null;
  const actualiser = () => {
    if (entraide.resolue) {
      ligne.remove();
      zoneUrgences.hidden = !urgences.children.length;
      return;
    }
    const nouveau = boutonsEntraide(donnees, actualiser);
    if (pied) {
      pied.replaceWith(nouveau);
    } else {
      ligne.append(rond, texte, nouveau);
    }
    pied = nouveau;
  };
  actualiser();
  return ligne;
}

async function chargerUrgences() {
  try {
    const { posts } = await appeler("/api/entraide/urgences");
    urgences.replaceChildren(...posts.map(ligneUrgence));
    zoneUrgences.hidden = !posts.length;
  } catch (erreur) {
    afficherMessage(erreur.message);
  }
}

chargerUrgences();
