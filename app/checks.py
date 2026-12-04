"""Garde-fous : on ne fait pas confiance au modèle, on vérifie ce qu'il renvoie."""
import re
import unicodedata
from datetime import date

from .schemas import Candidat

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normaliser(texte: str) -> str:
    sans_accents = unicodedata.normalize("NFD", texte)
    sans_accents = "".join(c for c in sans_accents if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sans_accents.lower())


def verifier(c: Candidat, texte_source: str) -> list[str]:
    alertes: list[str] = []
    ce_mois = date.today().strftime("%Y-%m")

    for champ in ("prenom", "nom", "email"):
        if getattr(c, champ) is None:
            alertes.append(f"Champ manquant : {champ}")

    if c.email and not EMAIL.match(c.email):
        alertes.append(f"Email au format invalide : {c.email}")

    if c.telephone and len(re.sub(r"\D", "", c.telephone)) < 9:
        alertes.append(f"Téléphone trop court : {c.telephone}")

    if not c.experiences and not c.formations:
        alertes.append("Aucune expérience ni formation détectée")

    for i, e in enumerate(c.experiences, start=1):
        if e.debut and e.fin and e.fin < e.debut:
            alertes.append(f"Expérience {i} ({e.poste}) : la fin ({e.fin}) précède le début ({e.debut})")
        if e.debut and e.debut > ce_mois:
            alertes.append(f"Expérience {i} ({e.poste}) : début dans le futur ({e.debut})")
        if e.en_cours and e.fin:
            alertes.append(f"Expérience {i} ({e.poste}) : marquée en cours mais avec une date de fin")

    # Anti-invention : chaque compétence extraite doit apparaître dans le CV
    source = _normaliser(texte_source)
    for comp in c.competences:
        if _normaliser(comp) not in source:
            alertes.append(f"Compétence non retrouvée dans le CV : {comp}")

    doublons = {x for x in c.competences if c.competences.count(x) > 1}
    for d in sorted(doublons):
        alertes.append(f"Compétence en double : {d}")

    return alertes
