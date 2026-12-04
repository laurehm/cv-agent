from app.checks import verifier
from app.schemas import Candidat, Experience, Formation

TEXTE = "Camille Exemple Développeuse back-end Java Spring Boot PostgreSQL Docker Master Informatique"


def candidat(**surcharge):
    base = dict(
        prenom="Camille", nom="Exemple", email="camille@example.com", telephone="06 12 34 56 78",
        competences=["Java", "PostgreSQL"],
        experiences=[Experience(poste="Dev", debut="2024-09", en_cours=True)],
        formations=[Formation(diplome="Master Informatique", annee=2024)],
    )
    base.update(surcharge)
    return Candidat(**base)


def test_profil_coherent_sans_alerte():
    assert verifier(candidat(), TEXTE) == []


def test_champs_manquants():
    alertes = verifier(candidat(email=None, nom=None), TEXTE)
    assert "Champ manquant : email" in alertes and "Champ manquant : nom" in alertes


def test_email_invalide():
    assert any("format invalide" in a for a in verifier(candidat(email="camille.example.com"), TEXTE))


def test_fin_avant_debut():
    exp = Experience(poste="Analyste", debut="2023-06", fin="2022-01")
    assert any("précède le début" in a for a in verifier(candidat(experiences=[exp]), TEXTE))


def test_debut_dans_le_futur():
    exp = Experience(poste="Dev", debut="2999-01")
    assert any("futur" in a for a in verifier(candidat(experiences=[exp]), TEXTE))


def test_competence_inventee_par_le_modele():
    alertes = verifier(candidat(competences=["Java", "Kubernetes"]), TEXTE)
    assert "Compétence non retrouvée dans le CV : Kubernetes" in alertes
    assert not any("Java" in a for a in alertes)


def test_competence_avec_accents_et_casse_differents():
    texte = "Expérience en développement, gestion de projet"
    c = candidat(competences=["Gestion de Projet"])
    assert verifier(c, texte) == []


def test_en_cours_avec_date_de_fin():
    exp = Experience(poste="Dev", debut="2024-01", fin="2024-06", en_cours=True)
    assert any("en cours" in a for a in verifier(candidat(experiences=[exp]), TEXTE))


def test_aucune_experience_ni_formation():
    assert any("Aucune expérience" in a for a in verifier(candidat(experiences=[], formations=[]), TEXTE))
