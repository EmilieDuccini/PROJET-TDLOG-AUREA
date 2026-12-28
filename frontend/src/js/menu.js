const tiroir = document.getElementById("tiroir");
const menu = tiroir.querySelector(".menu");
const petitEcran = window.matchMedia("(max-width: 899.98px)");

function fermerMenu() {
  tiroir.classList.remove("ouvert");
}

document.getElementById("burger").addEventListener("click", () => {
  tiroir.classList.add("ouvert");
});

document.getElementById("voile").addEventListener("click", fermerMenu);


let departX = null;
let decalage = 0;

menu.addEventListener("touchstart", (evenement) => {
  if (!petitEcran.matches) {
    return;
  }
  departX = evenement.touches[0].clientX;
  decalage = 0;
  menu.style.transition = "none";
}, { passive: true });

menu.addEventListener("touchmove", (evenement) => {
  if (departX === null) {
    return;
  }
  decalage = Math.min(0, evenement.touches[0].clientX - departX);
  menu.style.transform = `translateX(${decalage}px)`;
}, { passive: true });

function relacher() {
  if (departX === null) {
    return;
  }
  departX = null;
  menu.style.transition = "";
  menu.style.transform = "";
  if (decalage < -70) {
    fermerMenu();
  }
}

menu.addEventListener("touchend", relacher);
menu.addEventListener("touchcancel", relacher);

const zoneCreer = document.getElementById("creer");

if (zoneCreer) {
  const boutonCreer = document.getElementById("creer-bouton");

  const basculerCreer = (ouvert) => {
    zoneCreer.classList.toggle("ouvert", ouvert);
    boutonCreer.setAttribute("aria-expanded", String(ouvert));
  };

  boutonCreer.addEventListener("click", () => basculerCreer(!zoneCreer.classList.contains("ouvert")));
  document.getElementById("creer-voile").addEventListener("click", () => basculerCreer(false));

  document.addEventListener("keydown", (evenement) => {
    if (evenement.key === "Escape") {
      basculerCreer(false);
    }
  });
}

document.addEventListener("keydown", (evenement) => {
  if (evenement.key === "Escape") {
    fermerMenu();
  }
});

document.querySelectorAll("[data-bientot]").forEach((element) => {
  element.addEventListener("click", () => {
    fermerMenu();
    afficherMessage(element.dataset.bientot);
  });
});

const basculeTheme = document.getElementById("bascule-theme");

basculeTheme.checked = document.documentElement.dataset.theme === "lilas";
basculeTheme.addEventListener("change", () => {
  if (basculeTheme.checked) {
    document.documentElement.dataset.theme = "lilas";
    localStorage.setItem("theme", "lilas");
  } else {
    delete document.documentElement.dataset.theme;
    localStorage.removeItem("theme");
  }
});
