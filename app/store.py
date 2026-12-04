"""Petite base de candidats de test : un fichier SQLite qui reçoit les profils validés."""
import json
import os
import sqlite3

CHEMIN = os.getenv("ATS_DB", "candidats.sqlite3")


def _conn():
    c = sqlite3.connect(CHEMIN)
    c.execute(
        "CREATE TABLE IF NOT EXISTS candidats (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "prenom TEXT, nom TEXT, email TEXT, titre TEXT, a_verifier INTEGER, "
        "payload TEXT NOT NULL, cree_le TEXT DEFAULT CURRENT_TIMESTAMP)"
    )
    return c


def ajouter(resultat: dict) -> int:
    cand = resultat["candidat"]
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO candidats (prenom, nom, email, titre, a_verifier, payload) VALUES (?, ?, ?, ?, ?, ?)",
            (
                cand.get("prenom"),
                cand.get("nom"),
                cand.get("email"),
                cand.get("titre"),
                int(resultat["a_verifier"]),
                json.dumps(resultat, ensure_ascii=False),
            ),
        )
        return cur.lastrowid


def lister() -> list[dict]:
    with _conn() as c:
        c.row_factory = sqlite3.Row
        lignes = c.execute(
            "SELECT id, prenom, nom, email, titre, a_verifier, cree_le FROM candidats ORDER BY id DESC"
        ).fetchall()
    return [dict(l) for l in lignes]
