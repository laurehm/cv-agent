from typing import Optional

from pydantic import BaseModel, Field

MOIS = r"^\d{4}-\d{2}$"  # AAAA-MM


class Experience(BaseModel):
    poste: str
    entreprise: Optional[str] = None
    debut: Optional[str] = Field(None, pattern=MOIS, description="AAAA-MM")
    fin: Optional[str] = Field(None, pattern=MOIS, description="AAAA-MM, null si en cours ou absent")
    en_cours: bool = False


class Formation(BaseModel):
    diplome: str
    etablissement: Optional[str] = None
    annee: Optional[int] = None


class Langue(BaseModel):
    langue: str
    niveau: Optional[str] = None


class Candidat(BaseModel):
    """Profil extrait d'un CV. Null si l'information est absente du CV.

    Volontairement, on n'extrait ni âge, ni photo, ni nationalité, ni situation familiale :
    ces informations n'ont pas à entrer dans un tri de candidatures.
    """

    prenom: Optional[str] = None
    nom: Optional[str] = None
    email: Optional[str] = None
    telephone: Optional[str] = None
    titre: Optional[str] = Field(None, description="Intitulé du profil, par exemple « Développeuse back-end »")
    competences: list[str] = Field(default_factory=list)
    langues: list[Langue] = Field(default_factory=list)
    experiences: list[Experience] = Field(default_factory=list)
    formations: list[Formation] = Field(default_factory=list)


class ResultatExtraction(BaseModel):
    candidat: Candidat
    alertes: list[str]
    a_verifier: bool
