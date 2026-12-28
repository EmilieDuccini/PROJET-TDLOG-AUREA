const armoire = document.getElementById("armoire");
const pieces = [...armoire.querySelectorAll(".piece")];
const legende = document.getElementById("legende-armoire");

let choisie = null;

function choisir(piece) {
  if (piece === choisie) {
    return;
  }
  pieces.forEach((autre) => autre.classList.toggle("choisie", autre === piece));
  choisie = piece;
  if (!piece) {
    legende.classList.remove("visible");
    return;
  }
  legende.querySelector("b").textContent = piece.dataset.libelle;
  legende.querySelector("span").textContent = piece.dataset.nombre;
  legende.href = piece.href;
  legende.classList.add("visible");
}

function pieceSous(x, y) {
  const element = document.elementFromPoint(x, y);
  return element ? element.closest(".piece") : null;
}

pieces.forEach((piece) => {
  piece.addEventListener("mouseenter", () => choisir(piece));
  piece.addEventListener("focus", () => choisir(piece));
});

let depart = null;
let glisse = false;

armoire.addEventListener("touchstart", (evenement) => {
  depart = { x: evenement.touches[0].clientX, y: evenement.touches[0].clientY };
  glisse = false;
}, { passive: true });

armoire.addEventListener("touchmove", (evenement) => {
  const { clientX, clientY } = evenement.touches[0];
  const dx = Math.abs(clientX - depart.x);
  if (!glisse && dx > 8 && dx > Math.abs(clientY - depart.y)) {
    glisse = true;
  }
  if (glisse) {
    const piece = pieceSous(clientX, clientY);
    if (piece) {
      choisir(piece);
    }
  }
}, { passive: true });

armoire.addEventListener("click", (evenement) => {
  if (glisse) {
    evenement.preventDefault();
    glisse = false;
  }
}, true);

// Les portes s'ouvrent quand l'armoire apparaît : tout de suite sur la page Garde-robe,
// au clic sur l'onglet dans un profil.
new IntersectionObserver((entrees, observateur) => {
  if (entrees.some((entree) => entree.isIntersecting)) {
    observateur.disconnect();
    window.requestAnimationFrame(() => armoire.classList.add("ouverte"));
  }
}).observe(armoire);
