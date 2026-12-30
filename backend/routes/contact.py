from flask import Blueprint, render_template, session

bp = Blueprint("contact", __name__)

# Adresse provisoire : à remplacer par la vraie adresse mail d'AURÉA.
EMAIL_CONTACT = "contact.equipe.aurea@gmail.com"


@bp.get("/contact")
def page_contact():
    return render_template(
        "contact.html",
        email_contact=EMAIL_CONTACT,
        connectee="utilisatrice_id" in session,
    )
