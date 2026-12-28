const questionnaire = document.getElementById("questionnaire");
const questions = JSON.parse(document.getElementById("donnees").textContent);
const zoneQuestion = document.getElementById("question");
const avancee = document.getElementById("avancee");
const boutonPrecedent = document.getElementById("precedent");
const boutonSuivant = document.getElementById("suivant");
const boutonPasser = document.getElementById("passer");
const etatQuestion = document.getElementById("etat");
const seuleQuestion = questionnaire.dataset.seule === "oui";
const libresMax = Number(questionnaire.dataset.libresMax);
const NOMBRE_RAPIDES = 8;

let rang = Number(questionnaire.dataset.depart);
let champLibre = null;

function simplifierTexte(texte) {
  return texte.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();
}

function memeTexte(a, b) {
  return simplifierTexte(a) === simplifierTexte(b);
}

function basculerChoix(question, nom) {
  question.choix = question.choix.includes(nom)
    ? question.choix.filter((autre) => autre !== nom)
    : [...question.choix, nom];
}

function ajouterLibre(question, texte) {
  const propre = texte.trim().replace(/\s+/g, " ");
  if (!propre) {
    return;
  }
  const connu = question.options.find((option) => memeTexte(option, propre));
  if (connu) {
    if (!question.choix.includes(connu)) {
      basculerChoix(question, connu);
    }
  } else if (!question.libres.some((libre) => memeTexte(libre, propre))) {
    if (question.libres.length >= libresMax) {
      etatQuestion.textContent = `Tu peux en ajouter ${libresMax} au maximum.`;
      return;
    }
    question.libres.push(propre);
  }
}

function pastilleChoix(nom, choisie, action) {
  const pastille = creer("button", choisie ? "puce active" : "puce");
  pastille.type = "button";
  pastille.setAttribute("aria-pressed", String(choisie));
  pastille.textContent = nom;
  pastille.addEventListener("click", action);
  return pastille;
}

function menuDeroulant(question, apres) {
  const menu = creer("div", "deroulant");
  const ouvrir = creer("button", "deroulant-bouton");
  ouvrir.type = "button";
  ouvrir.setAttribute("aria-expanded", "false");
  ouvrir.append(creer("span", "", `Voir toute la liste (${question.options.length})`), icone("chevron-down"));
  const panneau = creer("div", "deroulant-panneau");
  panneau.hidden = true;
  const filtre = creer("input", "champ-texte");
  filtre.type = "search";
  filtre.placeholder = "Chercher dans la liste";
  filtre.setAttribute("aria-label", "Chercher dans la liste");
  const liste = creer("div", "deroulant-liste");
  const tri = [...question.options].sort((a, b) => a.localeCompare(b, "fr"));

  const remplir = () => {
    const mot = simplifierTexte(filtre.value);
    const trouves = tri.filter((option) => simplifierTexte(option).includes(mot));
    liste.replaceChildren(...trouves.map((option) => {
      const ligne = creer("label", "deroulant-option");
      const coche = creer("input");
      coche.type = "checkbox";
      coche.checked = question.choix.includes(option);
      coche.addEventListener("change", () => {
        basculerChoix(question, option);
        apres();
      });
      ligne.append(coche, creer("span", "", option));
      return ligne;
    }));
    if (mot && !tri.some((option) => memeTexte(option, mot))) {
      const ajouter = creer("button", "deroulant-option ajouter");
      ajouter.type = "button";
      ajouter.append(icone("plus"), creer("span", "", `Ajouter « ${filtre.value.trim()} »`));
      ajouter.addEventListener("click", () => {
        ajouterLibre(question, filtre.value.slice(0, champLibre.maxLength));
        filtre.value = "";
        remplir();
        apres();
      });
      liste.appendChild(ajouter);
    }
  };

  ouvrir.addEventListener("click", () => {
    panneau.hidden = !panneau.hidden;
    ouvrir.setAttribute("aria-expanded", String(!panneau.hidden));
    if (!panneau.hidden) {
      remplir();
    }
  });
  filtre.addEventListener("input", remplir);
  panneau.append(filtre, liste);
  menu.append(ouvrir, panneau);
  menu.actualiser = () => {
    if (!panneau.hidden) {
      const position = liste.scrollTop;
      remplir();
      liste.scrollTop = position;
    }
  };
  return menu;
}

function blocImportance(question) {
  const bloc = creer("label", "importance");
  const valeur = creer("b");
  const curseur = creer("input");
  curseur.type = "range";
  curseur.min = 1;
  curseur.max = 10;
  curseur.value = question.importance || 5;
  const actualiser = () => {
    valeur.textContent = question.importance ? `${question.importance}/10` : "facultatif";
  };
  curseur.addEventListener("input", () => {
    question.importance = Number(curseur.value);
    actualiser();
  });
  actualiser();
  const titre = creer("span");
  titre.append("Ça compte beaucoup pour toi ? ", valeur);
  bloc.append(titre, curseur);
  return bloc;
}

function afficherQuestion() {
  const question = questions[rang];
  etatQuestion.textContent = "";
  const rapides = creer("div", "choix-rapides");
  const importance = blocImportance(question);

  const actualiser = () => {
    const premiers = question.options.slice(0, NOMBRE_RAPIDES);
    const autres = question.choix.filter((nom) => !premiers.includes(nom));
    rapides.replaceChildren(
      ...[...premiers, ...autres].map((nom) => pastilleChoix(nom, question.choix.includes(nom), () => {
        basculerChoix(question, nom);
        actualiser();
      })),
      ...question.libres.map((nom) => pastilleChoix(nom, true, () => {
        question.libres = question.libres.filter((autre) => autre !== nom);
        actualiser();
      }))
    );
    menu.actualiser();
    importance.hidden = !question.choix.length && !question.libres.length;
  };

  const libre = creer("form", "ajout-libre");
  const etiquette = creer("label", "", question.libre);
  const ligne = creer("div", "ajout-libre-ligne");
  champLibre = document.getElementById("champ-libre").content.firstElementChild.cloneNode();
  champLibre.id = "libre";
  champLibre.placeholder = question.exemple;
  etiquette.htmlFor = "libre";
  const ajouter = creer("button", "bouton-discret", "Ajouter");
  ajouter.type = "submit";
  ligne.append(champLibre, ajouter);
  libre.append(etiquette, ligne);
  libre.addEventListener("submit", (evenement) => {
    evenement.preventDefault();
    ajouterLibre(question, champLibre.value);
    champLibre.value = "";
    actualiser();
  });

  const menu = menuDeroulant(question, actualiser);
  const embleme = icone(question.icone);
  embleme.classList.add("question-icone");
  zoneQuestion.replaceChildren(embleme, creer("h1", "", question.question), rapides, menu, libre, importance);
  actualiser();

  boutonPrecedent.style.visibility = rang ? "visible" : "hidden";
  avancee.hidden = seuleQuestion;
  avancee.setAttribute("aria-valuenow", String(rang + 1));
  avancee.firstElementChild.style.width = `${((rang + 1) / questions.length) * 100}%`;
  boutonPasser.hidden = seuleQuestion;
  boutonSuivant.textContent = seuleQuestion ? "Enregistrer" : rang === questions.length - 1 ? "Terminer" : "Suivant";
  window.scrollTo(0, 0);
}

function changerQuestion(nouveau) {
  if (nouveau >= questions.length) {
    window.location.href = questionnaire.dataset.fin;
    return;
  }
  rang = nouveau;
  afficherQuestion();
}

function enregistrer(question) {
  return envoyerJson(`/api/interets/${question.code}`, {
    choix: question.choix, libres: question.libres, importance: question.importance,
  }, "PUT");
}

async function valider(reponse, apres) {
  boutonSuivant.disabled = true;
  boutonPasser.disabled = true;
  try {
    await enregistrer(reponse);
    apres();
  } catch (erreur) {
    etatQuestion.textContent = erreur.message;
  } finally {
    boutonSuivant.disabled = false;
    boutonPasser.disabled = false;
  }
}

const depart = JSON.parse(document.getElementById("donnees").textContent);

boutonSuivant.addEventListener("click", () => {
  ajouterLibre(questions[rang], champLibre.value);
  valider(questions[rang], () => {
    depart[rang] = structuredClone(questions[rang]);
    changerQuestion(rang + 1);
  });
});

boutonPasser.addEventListener("click", () => {
  const initiale = depart[rang];
  Object.assign(questions[rang], {
    choix: [...initiale.choix], libres: [...initiale.libres], importance: initiale.importance,
  });
  valider(questions[rang], () => changerQuestion(rang + 1));
});

boutonPrecedent.addEventListener("click", () => changerQuestion(rang - 1));

document.getElementById("quitter").addEventListener("click", () => {
  if (questionnaire.dataset.premiere !== "oui") {
    window.location.href = questionnaire.dataset.fin;
    return;
  }
  ouvrirFeuille((corps, fermer) => {
    corps.append(
      creer("p", "feuille-titre", "Répondre plus tard ?"),
      creer("p", "feuille-note", "Tes réponses déjà validées sont gardées. Tu retrouveras les questions sur ton profil."),
      optionFeuille("clock", "Plus tard", () => {
        window.location.href = questionnaire.dataset.accueil;
      }),
      optionFeuille("player-skip-forward", "Passer toutes les questions", async () => {
        try {
          await appeler("/api/interets/passer", { method: "POST" });
          window.location.href = questionnaire.dataset.fin;
        } catch (erreur) {
          fermer();
          afficherMessage(erreur.message);
        }
      }),
      optionFeuille("pencil", "Continuer à répondre", fermer)
    );
  });
});

afficherQuestion();
