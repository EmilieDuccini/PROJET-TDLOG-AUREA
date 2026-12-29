"""La cloche : tout ce qui m'attend, regroupé pour ne jamais faire une avalanche.

« On t'attend » : une fille attend une réponse. C'est ce qui allume le point doré.
Le reste (sorties proches, réponses et j'aime reçus) n'alerte pas : il est derrière « Voir plus ».
Une ligne résume toujours plusieurs personnes : « Lucie, Elena et 6 autres te font signe ».
"""
from datetime import datetime, timedelta

from flask import Blueprint, jsonify, session, url_for

from modeles import amitie, demande, entraide, evenement, notification
from routes.outils import adresse_photo, exiger_connexion, initiales
from routes.residence import JOURS, enumerer, heure, prenom

bp = Blueprint("notifications", __name__)
bp.before_request(exiger_connexion)

VISAGES = 2
SORTIES = 3
PROCHAINS_JOURS = 7
LONGUEUR_EXTRAIT = 40
PUBLICATIONS = 3
AUTRICE_ANONYME = "l'autrice"


def ligne(adresse, personnes, suite_phrase, detail, icone="users", nouveau=False):
    """Une ligne de la cloche. personnes : [(nom, photo)], une seule fois chacune."""
    personnes = list(dict.fromkeys(personnes))
    qui = enumerer(prenom(nom) for nom, _ in personnes)
    return {
        "adresse": adresse,
        "qui": qui[:1].upper() + qui[1:],
        "phrase": suite_phrase[len(personnes) > 1] if isinstance(suite_phrase, tuple) else suite_phrase,
        "detail": detail,
        "icone": icone,
        "nouveau": nouveau,
        "visages": [
            {
                "initiales": "?" if nom == AUTRICE_ANONYME else initiales(nom),
                "photo_profil": adresse_photo(photo),
            }
            for nom, photo in personnes[:VISAGES]
        ],
        "reste": max(0, len(personnes) - VISAGES),
    }


def extrait(publication, sans_texte="Ta photo"):
    texte = " ".join((publication["titre"] or publication["contenu"] or "").split())
    if not texte:
        return sans_texte
    if len(texte) > LONGUEUR_EXTRAIT:
        texte = texte[:LONGUEUR_EXTRAIT].rstrip() + "…"
    return f"«\N{NO-BREAK SPACE}{texte}\N{NO-BREAK SPACE}»"  # le guillemet ne part jamais seul à la ligne


def amies_qui_attendent(moi):
    lignes = []
    adresse = url_for("rencontres.page_amies")
    nouvelles = [amie for amie in amitie.lister_amies(moi) if not amie["vue"]]
    if nouvelles:
        lignes.append(ligne(
            adresse, [(a["nom"], a["photo"]) for a in nouvelles], ("t'a dit oui", "t'ont dit oui"),
            "Vous êtes amies : écris la première", nouveau=True,
        ))
    demandes = amitie.demandes_recues(moi)
    if demandes:
        lignes.append(ligne(
            adresse, [(d["nom"], d["photo"]) for d in demandes], ("te fait signe", "te font signe"),
            "Va voir qui elles sont" if len(demandes) > 1 else "Va voir qui elle est",
            nouveau=any(not d["vue"] for d in demandes),
        ))
    return lignes


def en_bref(lignes, plusieurs):
    """Le titre s'il n'y en a qu'un, sinon « 3 vêtements »."""
    titres = list(dict.fromkeys(ligne["titre"] for ligne in lignes))
    return titres[0] if len(titres) == 1 else f"{len(titres)} {plusieurs}"


def aides_recues(moi):
    lignes = []
    for publication in entraide.mes_demandes(moi):
        if publication["resolue"]:
            continue
        aides = [a for a in entraide.lister_aides(publication["id"]) if not a["vue"]]
        if aides:
            lignes.append(ligne(
                url_for("entraide.page_coups_de_main", onglet="recues"),
                [(a["auteur_nom"], a["auteur_photo"]) for a in aides],
                ("propose de t'aider", "proposent de t'aider"), publication["titre"], nouveau=True,
            ))
    return lignes


def regrouper_aides(aides, phrase, nouveau=False):
    """Une ligne pour toutes les demandes où je proposais mon aide et qui en sont au même point."""
    if not aides:
        return []
    return [ligne(
        url_for("entraide.page_coups_de_main", onglet="donnees"),
        [
            (AUTRICE_ANONYME, None) if a["anonyme"] and not a["acceptee"] else (a["auteur_nom"], a["auteur_photo"])
            for a in aides
        ],
        phrase, en_bref(aides, "demandes"), nouveau=nouveau,
    )]


def aides_acceptees(moi):
    return regrouper_aides(
        [a for a in entraide.mes_aides(moi) if a["acceptee"] and not a["resolue"] and not a["vue_aidante"]],
        ("dit oui à ton aide", "disent oui à ton aide"), nouveau=True,
    )


def aides_reglees(moi):
    return regrouper_aides(
        [a for a in entraide.mes_aides(moi) if a["resolue"] and not a["vue_aidante"]],
        ("n'a plus besoin d'aide, merci à toi", "n'ont plus besoin d'aide, merci à toi"),
    )


def regrouper_demandes(demandes, cote, phrase, onglet):
    """Une ligne pour toutes les demandes de vêtements qui en sont au même point."""
    if not demandes:
        return []
    return [ligne(
        url_for("garde_robe.page_demandes", onglet=onglet),
        [(d[f"{cote}_nom"], d[f"{cote}_photo"]) for d in demandes],
        phrase,
        en_bref(demandes, "vêtements"),
        nouveau=any(not d["vue_proprietaire" if onglet == "recues" else "vue_demandeuse"] for d in demandes),
    )]


def garde_robe_qui_attend(moi):
    recues, envoyees = demande.recues(moi), demande.envoyees(moi)
    return [
        *regrouper_demandes(
            [d for d in recues if d["statut"] == "en_attente"], "demandeuse",
            ("aimerait t'emprunter un vêtement", "aimeraient t'emprunter un vêtement"), "recues",
        ),
        *regrouper_demandes(
            [d for d in recues if d["statut"] == "acceptee" and not d["vue_proprietaire"]], "demandeuse",
            ("prend ce que tu donnes", "prennent ce que tu donnes"), "recues",
        ),
        *regrouper_demandes(
            [d for d in envoyees if d["statut"] == "acceptee" and not d["vue_demandeuse"]], "proprietaire",
            ("est d'accord pour te prêter", "sont d'accord pour te prêter"), "envoyees",
        ),
    ]


def garde_robe_pour_info(moi):
    recues, envoyees = demande.recues(moi), demande.envoyees(moi)
    return [
        *regrouper_demandes(
            [d for d in envoyees if d["statut"] == "refusee" and not d["vue_demandeuse"]], "proprietaire",
            ("ne peut pas te prêter", "ne peuvent pas te prêter"), "envoyees",
        ),
        *regrouper_demandes(
            [d for d in recues if d["statut"] == "annulee" and not d["vue_proprietaire"]], "demandeuse",
            ("a annulé sa demande", "ont annulé leur demande"), "recues",
        ),
    ]


def quand_dire(quand, maintenant):
    ecart = (quand.date() - maintenant.date()).days
    jour = {0: "Aujourd'hui", 1: "Demain"}.get(ecart, JOURS[quand.weekday()].capitalize())
    return f"{jour}, {heure(quand)}"


def sorties_proches(moi):
    """Mes sorties et celles de mes amies, dans les 7 jours."""
    maintenant = datetime.now()
    limite = maintenant + timedelta(days=PROCHAINS_JOURS)
    lignes = []
    for sortie in evenement.lister_a_venir(moi, maintenant.strftime("%Y-%m-%d %H:%M")):
        quand = datetime.fromisoformat(sortie["date_evenement"])
        if quand > limite or len(lignes) == SORTIES:
            break
        seules = evenement.lister_seules(sortie["id"], moi)
        personnes = seules or evenement.lister_amies(sortie["id"], moi)
        if not personnes and not sortie["participe"]:
            continue
        if seules:
            phrase = ("vient seule, comme toi", "viennent seules, comme toi")
        elif sortie["officiel"]:
            phrase = ("y va", "y vont")
        else:
            phrase = ("est intéressée", "sont intéressées")
        lignes.append(ligne(
            url_for("accueil.page_publication", identifiant=sortie["id"]),
            [(p["nom"], p["photo"]) for p in personnes],
            phrase if personnes else "C'est bientôt",
            f"{sortie['titre']}, {quand_dire(quand, maintenant).lower()}", icone="calendar-event",
        ))
    return lignes


def regrouper_reponses(reponses, detail):
    """Une ligne par publication. Elle ouvre la réponse la plus récente."""
    par_publication = {}
    for reponse in reponses:
        par_publication.setdefault(reponse["id"], []).append(reponse)
    return [
        ligne(
            url_for(
                "accueil.page_publication", identifiant=identifiant,
                _anchor=f"commentaire-{recues[0]['commentaire_id']}",
            ),
            [(AUTRICE_ANONYME, None) if r["autrice_anonyme"] else (r["nom"], r["photo"]) for r in recues],
            ("t'a répondu", "t'ont répondu"), detail(recues[0]),
        )
        for identifiant, recues in list(par_publication.items())[:PUBLICATIONS]
    ]


def mes_commentaires(reponses):
    """Les réponses à ce que j'ai écrit sous la publication d'une autre."""
    return regrouper_reponses(
        [r for r in reponses if not r["chez_moi"]], lambda r: f"Sous {extrait(r, 'une photo')}"
    )


def mes_publications(moi, reponses):
    lignes = regrouper_reponses([r for r in reponses if r["chez_moi"]], extrait)
    for publication in notification.compter_aimes(moi):
        n = publication["n"]
        lignes.append({
            **ligne(
                url_for("accueil.page_publication", identifiant=publication["id"]), [],
                f"{'ont' if n > 1 else 'a'} aimé", extrait(publication), icone="heart",
            ),
            "qui": f"{n} filles" if n > 1 else "Une fille",
        })
    return lignes


@bp.get("/api/notifications")
def api_notifications():
    moi = session["utilisatrice_id"]
    reponses = notification.lister_reponses(moi)
    suite = [
        {"titre": "Bientôt", "lignes": sorties_proches(moi)},
        {"titre": "Entraide", "lignes": aides_reglees(moi)},
        {"titre": "Garde-robe", "lignes": garde_robe_pour_info(moi)},
        {"titre": "Tes publications", "lignes": mes_publications(moi, reponses)},
        {"titre": "Tes commentaires", "lignes": mes_commentaires(reponses)},
    ]
    return jsonify({
        "attend": [
            *amies_qui_attendent(moi), *aides_recues(moi), *aides_acceptees(moi), *garde_robe_qui_attend(moi),
        ],
        "suite": [groupe for groupe in suite if groupe["lignes"]],
    })
