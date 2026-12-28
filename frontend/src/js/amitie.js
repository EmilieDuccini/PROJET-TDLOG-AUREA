// Choix sur un profil et petite fête quand deux personnes se choisissent.
// Partagé par la pile de Rencontres, la page « Mes amies » et le profil.
const mouvementReduit = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function envoyerChoix(identifiant, choix) {
  return envoyerJson(`/api/rencontres/${identifiant}`, { choix }, "PUT");
}

function retirerAmie(identifiant, prenom, apres) {
  confirmer(`Retirer ${prenom} de tes amies ? Vous ne verrez plus ce que vous réservez à vos amies. Aucun message ne lui est envoyé.`, "Retirer", async () => {
    try {
      await appeler(`/api/amies/${identifiant}`, { method: "DELETE" });
      apres();
    } catch (erreur) {
      afficherMessage(erreur.message);
    }
  });
}

function etincelles(zone, x, y, nombre = 22) {
  if (mouvementReduit) {
    return;
  }
  const formes = ["sparkles", "heart-filled", "star-filled"];
  for (let i = 0; i < nombre; i += 1) {
    const grain = icone(formes[i % formes.length]);
    grain.classList.add("etincelle");
    grain.style.left = `${x}px`;
    grain.style.top = `${y}px`;
    grain.style.fontSize = `${12 + Math.random() * 20}px`;
    zone.appendChild(grain);
    const angle = (i / nombre) * Math.PI * 2 + Math.random() * 0.5;
    const distance = 90 + Math.random() * 190;
    const dx = Math.cos(angle) * distance;
    const dy = Math.sin(angle) * distance;
    grain.animate([
      { transform: "translate(-50%, -50%) scale(0) rotate(0deg)", opacity: 1 },
      { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px)) scale(1.1) rotate(${Math.random() * 180 - 90}deg)`, opacity: 1, offset: 0.55 },
      { transform: `translate(calc(-50% + ${dx * 1.15}px), calc(-50% + ${dy + 120}px)) scale(0.3) rotate(${Math.random() * 360 - 180}deg)`, opacity: 0 },
    ], { duration: 1100 + Math.random() * 700, easing: "cubic-bezier(0.16, 0.8, 0.4, 1)", fill: "forwards" })
      .finished.then(() => grain.remove(), () => grain.remove());
  }
}

function portraitRond(personne, classe) {
  const rond = creer("span", `fete-portrait ${classe}`, personne.photo ? "" : personne.initiales);
  if (personne.photo) {
    const image = creer("img");
    image.src = personne.photo;
    image.alt = "";
    rond.appendChild(image);
  }
  return rond;
}

// Se termine quand la personne ferme la fenêtre.
function feterAmitie({ amie, moi }) {
  return new Promise((fini) => {
    const fenetreFete = creer("dialog", "fete");
    const duo = creer("div", "fete-duo");
    duo.append(portraitRond(moi, "moi"), portraitRond(amie, "elle"), creer("span", "fete-coeur"));
    duo.lastChild.appendChild(icone("heart-handshake"));

    const contacts = creer("ul", "contacts-liste");
    amie.contacts.forEach((contact) => {
      const ligne = creer("li", "contact");
      const texte = creer("span", "contact-texte");
      texte.append(creer("small", "", contact.libelle), creer("b", "", contact.valeur));
      const copie = bouton("contact-copier", `Copier : ${contact.libelle}`, "copy");
      copie.dataset.copier = contact.valeur;
      copie.appendChild(creer("span", "", "Copier"));
      ligne.append(icone(contact.icone), texte, copie);
      contacts.appendChild(ligne);
    });

    const continuer = creer("button", "bouton-principal grand", "Continuer");
    continuer.type = "button";
    continuer.addEventListener("click", () => fenetreFete.close());
    fenetreFete.append(
      duo,
      creer("h2", "", "Vous êtes amies !"),
      creer("p", "", `${amie.prenom} avait envie de te connaître aussi. Écris-lui la première :`),
      contacts,
      continuer
    );
    fenetreFete.addEventListener("close", () => {
      fenetreFete.remove();
      fini();
    });
    document.body.appendChild(fenetreFete);
    fenetreFete.showModal();
    window.setTimeout(() => {
      const cadre = duo.getBoundingClientRect();
      etincelles(fenetreFete, cadre.left + cadre.width / 2, cadre.top + cadre.height / 2, 34);
    }, mouvementReduit ? 0 : 520);
  });
}
