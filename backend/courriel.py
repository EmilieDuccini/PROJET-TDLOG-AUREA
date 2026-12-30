"""Envoi des mails du site.

Tant que MAIL_ADRESSE et MAIL_MOT_DE_PASSE ne sont pas remplis dans backend/.env,
rien ne part : le mail s'affiche dans le terminal.
"""
import smtplib
import ssl
from email.message import EmailMessage

from flask import current_app


def envoyer(destinataire, sujet, texte):
    """Envoie le mail et dit si c'est réussi."""
    adresse = current_app.config["MAIL_ADRESSE"]
    mot_de_passe = current_app.config["MAIL_MOT_DE_PASSE"]
    if not adresse or not mot_de_passe:
        trait = "=" * 60
        print(f"\n{trait}\nMAIL (affiché ici, pas envoyé)\nÀ : {destinataire}\n"
              f"Sujet : {sujet}\n\n{texte}\n{trait}\n", flush=True)
        return True
    message = EmailMessage()
    message["From"] = f"AURÉA <{adresse}>"
    message["To"] = destinataire
    message["Subject"] = sujet
    message.set_content(texte)
    try:
        with smtplib.SMTP_SSL(
            current_app.config["MAIL_SERVEUR"], current_app.config["MAIL_PORT"],
            timeout=15, context=ssl.create_default_context(),
        ) as serveur:
            serveur.login(adresse, mot_de_passe)
            serveur.send_message(message)
    except (OSError, smtplib.SMTPException) as erreur:
        current_app.logger.error("Le mail n'est pas parti : %s", erreur)
        return False
    return True
