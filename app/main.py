import json
import logging
import time
import uuid

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile

from . import store
from .checks import verifier
from .llm import ExtracteurLLM
from .pdf import PdfSansTexte, lire_texte
from .schemas import ResultatExtraction

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("cv-agent")

app = FastAPI(title="Agent d'extraction de CV")

TAILLE_MAX = 5 * 1024 * 1024  # 5 Mo


def get_extracteur() -> ExtracteurLLM:
    return ExtracteurLLM()


def journal(**champs):
    # Logs en JSON, sans le contenu des CV : ce sont des données personnelles
    log.info(json.dumps(champs, ensure_ascii=False))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/extract", response_model=ResultatExtraction)
async def extract(file: UploadFile = File(...), extracteur: ExtracteurLLM = Depends(get_extracteur)):
    rid = uuid.uuid4().hex[:8]
    debut = time.time()
    contenu = await file.read()
    if len(contenu) > TAILLE_MAX:
        raise HTTPException(413, "Fichier trop gros (5 Mo maximum)")

    try:
        if (file.filename or "").lower().endswith(".pdf"):
            texte = lire_texte(contenu)
        else:
            texte = contenu.decode("utf-8")
    except PdfSansTexte as e:
        journal(id=rid, evenement="pdf_sans_texte")
        raise HTTPException(422, str(e))
    except Exception:
        journal(id=rid, evenement="fichier_illisible")
        raise HTTPException(422, "Fichier illisible (PDF ou texte attendu)")

    try:
        candidat = extracteur.extraire(texte)
    except Exception as e:
        journal(id=rid, evenement="erreur_modele", erreur=type(e).__name__)
        raise HTTPException(502, "Le service d'extraction est indisponible, réessayer plus tard")

    alertes = verifier(candidat, texte)
    journal(
        id=rid,
        evenement="extraction",
        nb_experiences=len(candidat.experiences),
        nb_alertes=len(alertes),
        duree_s=round(time.time() - debut, 2),
    )
    return ResultatExtraction(candidat=candidat, alertes=alertes, a_verifier=bool(alertes))


@app.post("/candidats", status_code=201)
def enregistrer(resultat: dict):
    if "candidat" not in resultat or "a_verifier" not in resultat:
        raise HTTPException(422, "Résultat d'extraction attendu")
    return {"id": store.ajouter(resultat)}


@app.get("/candidats")
def lister():
    return store.lister()
