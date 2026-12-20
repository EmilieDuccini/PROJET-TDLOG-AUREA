const tiroir = document.getElementById("tiroir");

function fermerMenu() {
  tiroir.classList.remove("ouvert");
}

document.getElementById("burger").addEventListener("click", () => {
  tiroir.classList.add("ouvert");
});

document.getElementById("voile").addEventListener("click", fermerMenu);

document.addEventListener("keydown", (evenement) => {
  if (evenement.key === "Escape") {
    fermerMenu();
  }
});

tiroir.querySelectorAll("button.lien-menu").forEach((lien) => {
  lien.addEventListener("click", fermerMenu);
});
