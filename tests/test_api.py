import io
from pathlib import Path

import anthropic
import httpx
import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from tenacity import wait_none

from app import store
from app.llm import ExtracteurLLM
from app.main import app, get_extracteur
from app.pdf import PdfSansTexte, lire_texte
from app.schemas import Candidat, Experience, Formation

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


class FauxExtracteur:
    """Remplace le modèle : renvoie un profil fixe, sans appel réseau."""

    def __init__(self, candidat):
        self.candidat = candidat
        self.texte_recu = None

    def extraire(self, texte):
        self.texte_recu = texte
        return self.candidat


def client_avec(candidat):
    faux = FauxExtracteur(candidat)
    app.dependency_overrides[get_extracteur] = lambda: faux
    return TestClient(app), faux


@pytest.fixture(autouse=True)
def nettoyage(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "CHEMIN", str(tmp_path / "candidats.sqlite3"))
    yield
    app.dependency_overrides.clear()


def candidat_ok():
    return Candidat(
        prenom="Camille", nom="Exemple", email="camille.exemple@example.com",
        competences=["Java", "Spring Boot", "PostgreSQL"],
        experiences=[Experience(poste="Développeuse back-end", entreprise="Atelier Fictif SAS",
                                debut="2024-09", en_cours=True)],
        formations=[Formation(diplome="Master Informatique", annee=2024)],
    )


def test_lecture_pdf():
    assert "camille.exemple@example.com" in lire_texte((SAMPLES / "cv_ok.pdf").read_bytes())


def test_pdf_sans_texte_refuse():
    w = PdfWriter()
    w.add_blank_page(200, 200)
    buf = io.BytesIO()
    w.write(buf)
    with pytest.raises(PdfSansTexte):
        lire_texte(buf.getvalue())


def test_extract_cv_ok():
    client, faux = client_avec(candidat_ok())
    r = client.post("/extract", files={"file": ("cv_ok.pdf", (SAMPLES / "cv_ok.pdf").read_bytes())})
    assert r.status_code == 200
    assert r.json()["a_verifier"] is False and r.json()["alertes"] == []
    assert "Camille Exemple" in faux.texte_recu


def test_extract_signale_competence_inventee():
    c = candidat_ok().model_copy(update={"competences": ["Java", "Kubernetes"]})
    client, _ = client_avec(c)
    r = client.post("/extract", files={"file": ("cv_ok.pdf", (SAMPLES / "cv_ok.pdf").read_bytes())})
    assert r.json()["a_verifier"] is True
    assert any("Kubernetes" in a for a in r.json()["alertes"])


def test_fichier_illisible():
    client, _ = client_avec(candidat_ok())
    assert client.post("/extract", files={"file": ("x.pdf", b"pas un pdf")}).status_code == 422


def test_modele_indisponible_renvoie_502():
    class Casse:
        def extraire(self, texte):
            raise RuntimeError("boom")

    app.dependency_overrides[get_extracteur] = lambda: Casse()
    assert TestClient(app).post("/extract", files={"file": ("f.txt", b"x")}).status_code == 502


def test_enregistre_et_liste_les_candidats():
    client = TestClient(app)
    resultat = {"candidat": {"prenom": "Camille", "nom": "Exemple", "email": "c@example.com", "titre": "Dev"},
                "alertes": [], "a_verifier": False}
    assert client.post("/candidats", json=resultat).status_code == 201
    lignes = client.get("/candidats").json()
    assert len(lignes) == 1 and lignes[0]["nom"] == "Exemple"


def test_nouvelles_tentatives_sur_erreur_reseau():
    """Le modèle échoue deux fois (réseau) puis répond : l'appel doit réussir."""
    requete = httpx.Request("POST", "http://exemple")
    appels = {"n": 0}

    class FauxMessages:
        def create(self, **kw):
            appels["n"] += 1
            if appels["n"] < 3:
                raise anthropic.APIConnectionError(request=requete)
            bloc = type("B", (), {"type": "tool_use", "input": candidat_ok().model_dump(mode="json")})()
            return type("R", (), {"content": [bloc]})()

    ex = ExtracteurLLM(client=type("C", (), {"messages": FauxMessages()})())
    ex.extraire.retry.wait = wait_none()
    assert ex.extraire("texte").nom == "Exemple"
    assert appels["n"] == 3
