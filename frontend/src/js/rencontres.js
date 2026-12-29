// La pile de profils : on glisse une carte à droite pour devenir amies, à gauche pour passer.
const zonePile = document.getElementById("pile");
const ambiance = document.getElementById("ambiance");
const gestes = document.getElementById("gestes");
const gesteAnnuler = document.getElementById("geste-annuler");
const annonce = document.getElementById("annonce");

const CARTES_VISIBLES = 3;
const SEUIL_DISTANCE = 0.28; // part de la largeur à parcourir pour valider le geste
const SEUIL_VITESSE = 0.55; // ou vitesse du doigt, en pixels par milliseconde
const DEBUT_GLISSE = 8;
const COURBE_SORTIE = "cubic-bezier(0.3, 0.6, 0.4, 1)";

let profils = [];
let cartes = []; // les cartes affichées, celle du dessus en premier
const dejaVus = new Set(); // choisis pendant cette visite : le serveur peut les renvoyer un instant
let dernier = null; // le dernier choix, pour pouvoir revenir en arrière
let chargement = null;
let aRelancer = false; // un choix fait pendant un chargement : la réponse sera déjà périmée
let rechargeUtile = true;

/* ---------- Fabriquer une carte ---------- */

function diapositives(profil) {
  const images = profil.photo ? [{ adresse: profil.photo, legende: null }] : [];
  return images.concat(profil.photos);
}

function lienCarte(profil, ancre, nomIcone, texte) {
  const lien = creer("a", "carte-lien");
  lien.href = `${profil.adresse}#${ancre}`;
  lien.draggable = false;
  lien.append(icone(nomIcone), creer("span", "", texte));
  return lien;
}

function fabriquerCarte(profil) {
  const carte = creer("article", "carte-rencontre");
  carte.setAttribute("aria-label", profil.nom);
  const photos = diapositives(profil);

  const cadre = creer("div", "carte-photos");
  photos.forEach((photo) => {
    const image = creer("img");
    image.alt = photo.legende || `Photo de ${profil.prenom}`;
    image.draggable = false;
    cadre.appendChild(image);
  });
  if (!photos.length) {
    cadre.appendChild(creer("span", "carte-initiales", profil.initiales));
  }

  const reperes = creer("div", "carte-reperes");
  photos.forEach(() => reperes.appendChild(creer("span")));
  reperes.hidden = photos.length < 2;
  reperes.classList.toggle("serres", photos.length > 12);

  const legende = creer("p", "carte-legende");
  let rang = 0;
  const montrerPhoto = (nouveau) => {
    rang = nouveau;
    // Seules la photo affichée et la suivante sont téléchargées : il peut y en avoir une trentaine.
    photos.slice(rang, rang + 2).forEach((photo, i) => {
      const image = cadre.children[rang + i];
      if (!image.src) {
        image.src = photo.adresse;
      }
    });
    [...cadre.children].forEach((image, i) => image.classList.toggle("visible", i === rang));
    [...reperes.children].forEach((repere, i) => repere.classList.toggle("passe", i <= rang));
    const texte = photos[rang] && photos[rang].legende;
    legende.hidden = !texte;
    legende.textContent = texte || "";
    if (cartes[0] === carte) {
      eclairer(photos[rang]);
    }
  };
  carte.montrerPhoto = (pas) => {
    const nouveau = rang + pas;
    if (nouveau < 0 || nouveau >= Math.max(1, photos.length)) {
      // Au bout des photos, la carte penche un peu pour dire « c'est tout ».
      carte.animate(
        [{ rotate: "0deg" }, { rotate: `${pas * 2.5}deg` }, { rotate: "0deg" }],
        { duration: mouvementReduit ? 1 : 260, easing: "ease-out" }
      );
      return;
    }
    montrerPhoto(nouveau);
  };
  carte.eclairer = () => eclairer(photos[rang]);

  const avant = creer("button", "carte-zone avant");
  avant.type = "button";
  avant.setAttribute("aria-label", "Photo précédente");
  avant.addEventListener("click", () => carte.montrerPhoto(-1));
  const apres = creer("button", "carte-zone apres");
  apres.type = "button";
  apres.setAttribute("aria-label", "Photo suivante");
  apres.addEventListener("click", () => carte.montrerPhoto(1));

  const texte = creer("div", "carte-texte");
  if (profil.a_demande) {
    const signe = creer("p", "carte-signe");
    signe.append(icone("sparkles"), creer("span", "", "Elle aimerait devenir ton amie"));
    texte.appendChild(signe);
  }
  texte.append(legende, creer("h2", "", profil.nom), creer("p", "carte-ecole", profil.ecole));
  if (profil.description) {
    texte.appendChild(creer("p", "carte-description", profil.description));
  }
  if (profil.nb_communs) {
    const communs = creer("ul", "carte-communs");
    communs.setAttribute("aria-label", "Vos points communs");
    profil.communs.forEach((nom) => communs.appendChild(creer("li", "", nom)));
    const reste = profil.nb_communs - profil.communs.length;
    if (reste > 0) {
      communs.appendChild(creer("li", "reste", `+ ${reste}`));
    }
    texte.appendChild(communs);
  }
  const liens = creer("div", "carte-liens");
  liens.append(
    lienCarte(profil, "publications", "layout-grid", "Son profil"),
    lienCarte(profil, "garde-robe", "hanger", "Garde-robe"),
    lienCarte(profil, "interets", "sparkles", "Intérêts")
  );
  texte.appendChild(liens);

  carte.append(
    cadre, reperes, avant, apres, texte,
    creer("span", "tampon amie", "Devenir amies"),
    creer("span", "tampon passer", "Passer")
  );
  montrerPhoto(0);
  rendreGlissable(carte);
  return carte;
}

/* ---------- La lumière derrière la pile reprend les couleurs de la photo ---------- */

function eclairer(photo) {
  const lueur = creer("div", "lueur");
  if (photo) {
    lueur.style.backgroundImage = `url("${photo.adresse}")`;
  }
  const anciennes = [...ambiance.children];
  ambiance.appendChild(lueur);
  window.setTimeout(() => anciennes.forEach((ancienne) => ancienne.remove()), mouvementReduit ? 0 : 900);
}

/* ---------- Ranger la pile ---------- */

function rangerPile(entree = false) {
  while (cartes.length < CARTES_VISIBLES && cartes.length < profils.length) {
    const carte = fabriquerCarte(profils[cartes.length]);
    const rang = cartes.length;
    carte.style.setProperty("--rang", String(entree ? rang : rang + 1));
    zonePile.prepend(carte);
    cartes.push(carte);
    if (entree && !mouvementReduit) {
      carte.animate([
        { translate: "0 90px", rotate: `${6 - rang * 5}deg`, opacity: 0 },
        { translate: "0 0", rotate: "0deg", opacity: 1 },
      ], { duration: 620, delay: (CARTES_VISIBLES - 1 - rang) * 110, easing: "cubic-bezier(0.34, 1.4, 0.64, 1)", fill: "backwards" });
    }
  }
  // Le navigateur doit voir la position de départ avant qu'on la change, sinon rien ne bouge.
  zonePile.getBoundingClientRect();
  cartes.forEach((carte, rang) => {
    carte.style.setProperty("--rang", String(rang));
    carte.inert = rang > 0;
  });
  gestes.hidden = !cartes.length;
  gesteAnnuler.disabled = !dernier;
  if (cartes.length) {
    zonePile.querySelector(".pile-fin")?.remove();
    cartes[0].eclairer();
    annonce.textContent = `${profils[0].nom}, ${profils[0].ecole}`;
  }
}

function viderPile() {
  cartes.forEach((carte) => carte.remove());
  cartes = [];
}

/* ---------- Glisser ---------- */

function placer(carte, dx, dy) {
  const part = Math.max(-1, Math.min(1, dx / (carte.offsetWidth * SEUIL_DISTANCE)));
  carte.style.transform = `translate(${dx}px, ${dy}px) rotate(${dx * 0.055}deg)`;
  carte.style.setProperty("--amie", String(Math.max(0, part)));
  carte.style.setProperty("--passer", String(Math.max(0, -part)));
  zonePile.style.setProperty("--avancee", String(Math.abs(part)));
}

function relacherCarte(carte) {
  carte.style.transform = "";
  carte.style.removeProperty("--amie");
  carte.style.removeProperty("--passer");
  zonePile.style.removeProperty("--avancee");
}

function rendreGlissable(carte) {
  let depart = null;
  let glisse = false;
  let dx = 0;
  let dy = 0;
  let trace = [];

  carte.addEventListener("pointerdown", (evenement) => {
    if (cartes[0] !== carte || !evenement.isPrimary || evenement.button !== 0) {
      return;
    }
    depart = { x: evenement.clientX, y: evenement.clientY };
    trace = [{ x: evenement.clientX, t: evenement.timeStamp }];
    glisse = false;
    dx = 0;
    dy = 0;
  });

  carte.addEventListener("pointermove", (evenement) => {
    if (!depart || !evenement.isPrimary) {
      return;
    }
    dx = evenement.clientX - depart.x;
    dy = evenement.clientY - depart.y;
    if (!glisse) {
      if (Math.abs(dx) < DEBUT_GLISSE || Math.abs(dx) < Math.abs(dy)) {
        return;
      }
      glisse = true;
      carte.setPointerCapture(evenement.pointerId);
      zonePile.classList.add("glisse");
    }
    trace = trace.filter((point) => evenement.timeStamp - point.t < 90);
    trace.push({ x: evenement.clientX, t: evenement.timeStamp });
    placer(carte, dx, dy * 0.35);
  });

  const finir = (evenement) => {
    if (!depart || !evenement.isPrimary) {
      return;
    }
    depart = null;
    if (!glisse) {
      return;
    }
    zonePile.classList.remove("glisse");
    const duree = evenement.timeStamp - trace[0].t;
    const vitesse = duree > 0 ? (evenement.clientX - trace[0].x) / duree : 0;
    const assezLoin = Math.abs(dx) > carte.offsetWidth * SEUIL_DISTANCE;
    const assezVite = Math.abs(vitesse) > SEUIL_VITESSE && Math.sign(vitesse) === Math.sign(dx);
    if (evenement.type === "pointerup" && cartes[0] === carte && (assezLoin || assezVite)) {
      choisir(dx > 0 ? "amie" : "passer");
    } else {
      relacherCarte(carte);
    }
  };
  carte.addEventListener("pointerup", finir);
  carte.addEventListener("pointercancel", finir);

  // Après un glissement, le navigateur envoie aussi un clic : on l'ignore.
  carte.addEventListener("click", (evenement) => {
    if (glisse) {
      evenement.preventDefault();
      evenement.stopPropagation();
      glisse = false;
    }
  }, true);
}

/* ---------- Choisir ---------- */

function envoler(carte, choix) {
  const sens = choix === "amie" ? 1 : -1;
  const depart = getComputedStyle(carte).transform;
  carte.classList.add("partie");
  carte.inert = true;
  carte.style.setProperty(`--${choix}`, "1");
  const distance = window.innerWidth / 2 + carte.offsetWidth;
  carte.animate([
    { transform: depart === "none" ? "translate(0, 0)" : depart, opacity: 1 },
    { transform: `translate(${sens * distance}px, ${choix === "amie" ? -60 : 40}px) rotate(${sens * 24}deg)`, opacity: choix === "amie" ? 1 : 0.2 },
  ], { duration: mouvementReduit ? 1 : 520, easing: COURBE_SORTIE, fill: "forwards" })
    .finished.then(() => carte.remove(), () => carte.remove());
}

async function choisir(choix) {
  if (!cartes.length) {
    return;
  }
  const profil = profils.shift();
  const carte = cartes.shift();
  dejaVus.add(profil.id);
  if (choix === "amie") {
    const cadre = carte.getBoundingClientRect();
    etincelles(document.body, cadre.left + cadre.width / 2, cadre.top + cadre.height * 0.45);
  }
  envoler(carte, choix);
  zonePile.style.removeProperty("--avancee");

  const envoi = envoyerChoix(profil.id, choix);
  const ceChoix = { profil, envoi };
  dernier = ceChoix;
  rangerPile();
  try {
    const reponse = await envoi;
    if (reponse.amies) {
      if (dernier === ceChoix) {
        dernier = null;
        gesteAnnuler.disabled = true;
      }
      await feterAmitie(reponse);
    }
  } catch (erreur) {
    afficherMessage(erreur.message);
    if (dernier === ceChoix) {
      dernier = null;
    }
    remettre(profil);
    return;
  }
  completer();
}

function remettre(profil, sens = 0) {
  dejaVus.delete(profil.id);
  profils = [profil, ...profils.filter((autre) => autre.id !== profil.id)];
  viderPile();
  rangerPile();
  if (sens && !mouvementReduit) {
    cartes[0].animate([
      { translate: `${sens * window.innerWidth * 0.7}px 0`, rotate: `${sens * 18}deg`, opacity: 0 },
      { translate: "0 0", rotate: "0deg", opacity: 1 },
    ], { duration: 460, easing: "cubic-bezier(0.34, 1.3, 0.64, 1)" });
  }
}

async function revenir() {
  if (!dernier) {
    return;
  }
  const { profil, envoi } = dernier;
  dernier = null;
  gesteAnnuler.disabled = true;
  try {
    const reponse = await envoi;
    if (reponse.amies) {
      return;
    }
    await appeler(`/api/rencontres/${profil.id}`, { method: "DELETE" });
    remettre(profil, -1);
  } catch (erreur) {
    afficherMessage(erreur.message);
  }
}

/* ---------- La suite de la pile ---------- */

function ajouterProfils(nouveaux) {
  const connus = new Set(profils.map((profil) => profil.id));
  const ajoutes = nouveaux.filter((profil) => !connus.has(profil.id) && !dejaVus.has(profil.id));
  profils.push(...ajoutes);
  return ajoutes.length;
}

async function completer() {
  if (profils.length > CARTES_VISIBLES) {
    return;
  }
  if (chargement) {
    aRelancer = true;
    return;
  }
  if (!rechargeUtile && profils.length) {
    return;
  }
  chargement = appeler("/api/rencontres");
  try {
    const suite = await chargement;
    rechargeUtile = ajouterProfils(suite.profils) > 0;
    if (profils.length) {
      rangerPile(!cartes.length);
    } else if (!aRelancer) {
      afficherFin(suite.passees);
    }
  } catch (erreur) {
    afficherMessage(erreur.message);
    if (!profils.length) {
      afficherFin(0);
    }
  } finally {
    chargement = null;
  }
  if (aRelancer) {
    aRelancer = false;
    completer();
  }
}

function afficherFin(passees) {
  zonePile.querySelector(".pile-fin")?.remove();
  const fin = creer("div", "pile-fin");
  const coeur = creer("div", "pile-fin-icone");
  coeur.appendChild(icone("sparkles"));
  fin.append(
    coeur,
    creer("h2", "", "Tu as fait le tour"),
    creer("p", "", "De nouvelles ingénieures arrivent régulièrement. Reviens bientôt !")
  );
  if (passees) {
    const revoir = creer("button", "bouton-principal", passees > 1 ? `Revoir les ${passees} profils passés` : "Revoir le profil passé");
    revoir.type = "button";
    revoir.addEventListener("click", async () => {
      revoir.disabled = true;
      try {
        const pile = await appeler("/api/rencontres/revoir", { method: "POST" });
        dejaVus.clear();
        dernier = null;
        rechargeUtile = true;
        ajouterProfils(pile.profils);
        rangerPile(true);
      } catch (erreur) {
        revoir.disabled = false;
        afficherMessage(erreur.message);
      }
    });
    fin.appendChild(revoir);
  }
  if (dernier) {
    const retour = creer("button", "bouton-discret", "Revenir au dernier profil");
    retour.type = "button";
    retour.addEventListener("click", revenir);
    fin.appendChild(retour);
  }
  zonePile.appendChild(fin);
  gestes.hidden = true;
  annonce.textContent = "Tu as vu tous les profils.";
}

/* ---------- Boutons et clavier ---------- */

document.getElementById("geste-passer").addEventListener("click", () => choisir("passer"));
document.getElementById("geste-amie").addEventListener("click", () => choisir("amie"));
gesteAnnuler.addEventListener("click", revenir);

document.addEventListener("keydown", (evenement) => {
  if (evenement.repeat || evenement.metaKey || evenement.ctrlKey || evenement.altKey || document.querySelector("dialog[open]") || !cartes.length) {
    return;
  }
  const actions = {
    ArrowRight: () => choisir("amie"),
    ArrowLeft: () => choisir("passer"),
    ArrowUp: () => cartes[0].montrerPhoto(1),
    ArrowDown: () => cartes[0].montrerPhoto(-1),
  };
  if (actions[evenement.key]) {
    evenement.preventDefault();
    actions[evenement.key]();
  }
});

// En revenant d'un profil avec le bouton « retour », la page gardée en mémoire peut être périmée.
window.addEventListener("pageshow", (evenement) => {
  if (evenement.persisted) {
    window.location.reload();
  }
});

const premierePile = JSON.parse(document.getElementById("donnees-pile").textContent);
profils = premierePile.profils;
if (profils.length) {
  rangerPile(true);
} else {
  afficherFin(premierePile.passees);
}
