"""Appel au modèle avec un schéma imposé (tool use) et des nouvelles tentatives."""
import logging
import os

import anthropic
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .schemas import Candidat

log = logging.getLogger("cv-agent")

MODELE = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")

CONSIGNE = (
    "Tu extrais le profil d'un candidat à partir du texte de son CV. "
    "Remplis uniquement ce qui est écrit dans le CV. "
    "Si une information est absente ou illisible, mets null (ou une liste vide) : n'invente rien, "
    "ne déduis pas de compétences qui ne sont pas citées. "
    "Les dates sont au format AAAA-MM. N'extrais ni âge, ni nationalité, ni situation familiale."
)

ERREURS_TEMPORAIRES = (
    anthropic.APIConnectionError,
    anthropic.RateLimitError,
    anthropic.InternalServerError,
)


class ExtracteurLLM:
    def __init__(self, client: anthropic.Anthropic | None = None):
        self.client = client or anthropic.Anthropic()  # lit ANTHROPIC_API_KEY

    @retry(
        retry=retry_if_exception_type(ERREURS_TEMPORAIRES),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        before_sleep=before_sleep_log(log, logging.WARNING),
        reraise=True,
    )
    def extraire(self, texte: str) -> Candidat:
        reponse = self.client.messages.create(
            model=MODELE,
            max_tokens=2000,
            system=CONSIGNE,
            tools=[
                {
                    "name": "enregistrer_candidat",
                    "description": "Enregistre le profil extrait du CV.",
                    "input_schema": Candidat.model_json_schema(),
                }
            ],
            tool_choice={"type": "tool", "name": "enregistrer_candidat"},
            messages=[{"role": "user", "content": f"CV :\n\n{texte}"}],
        )
        for bloc in reponse.content:
            if bloc.type == "tool_use":
                return Candidat.model_validate(bloc.input)
        raise ValueError("Le modèle n'a pas renvoyé de résultat structuré")
