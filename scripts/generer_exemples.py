"""Génère 3 CV fictifs dans samples/ (personnes, entreprises et coordonnées inventées)."""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

DOSSIER = Path(__file__).resolve().parent.parent / "samples"
DOSSIER.mkdir(exist_ok=True)


def cv(nom_fichier, lignes):
    c = canvas.Canvas(str(DOSSIER / nom_fichier), pagesize=A4)
    y = 800
    for ligne in lignes:
        if ligne.startswith("# "):
            y -= 12
            c.setFont("Helvetica-Bold", 12)
            ligne = ligne[2:]
        else:
            c.setFont("Helvetica", 10)
        c.drawString(55, y, ligne)
        y -= 16
    c.save()


cv("cv_ok.pdf", [
    "# Camille Exemple",
    "Développeuse back-end",
    "camille.exemple@example.com | 06 12 34 56 78",
    "# Compétences",
    "Java, Spring Boot, PostgreSQL, Docker, Git",
    "# Expériences",
    "Développeuse back-end, Atelier Fictif SAS (2024-09 - en cours)",
    "Stagiaire développement, Studio Imaginaire (2024-04 - 2024-08)",
    "# Formation",
    "Master Informatique, Université Exemple, 2024",
    "# Langues",
    "Français (natif), Anglais (B2)",
])
cv("cv_dates_incoherentes.pdf", [
    "# Jordan Modele",
    "Data analyst",
    "jordan.modele@example.com | 07 98 76 54 32",
    "# Compétences",
    "SQL, Python, Power BI",
    "# Expériences",
    "Data analyst, Banque Fictive, 2023-06 - 2022-01",
    "# Formation",
    "Licence MIAGE, Université Exemple, 2021",
])
cv("cv_incomplet.pdf", [
    "# Sam Essai",
    "Chef de projet",
    "# Compétences",
    "Gestion de projet, Excel",
    "# Expériences",
    "Chef de projet, Société Inventée, 2022-02 - 2024-11",
])
print("Exemples générés dans", DOSSIER)
