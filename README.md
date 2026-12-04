# Agent d'extraction de CV

Un petit service qui lit un CV (PDF avec du texte) et en sort un profil structuré : identité, email, compétences, langues, expériences, formations. Il vérifie ensuite lui-même que le résultat est crédible, et signale ce qui doit être relu par une personne avant d'entrer dans une base de candidats.

C'est la première brique d'un outil de recrutement (ATS) : avant de trier ou de comparer des candidats, il faut transformer des CV, tous différents, en données fiables.

## Ce que ça fait

1. Un CV arrive (webhook n8n ou appel direct à l'API).
2. L'API en extrait le texte, puis demande à un modèle de remplir un schéma fixe (Pydantic). Quand une information est absente, le modèle doit répondre `null` plutôt qu'inventer.
3. Des contrôles en code vérifient le résultat :
   - champs obligatoires présents (prénom, nom, email) et email au bon format ;
   - dates d'expériences cohérentes (fin après début, pas de début dans le futur, « en cours » sans date de fin) ;
   - **chaque compétence extraite doit apparaître dans le texte du CV**, ce qui attrape les compétences que le modèle aurait déduites ou inventées.
4. Si une alerte se déclenche, le profil est marqué `a_verifier` et une alerte part (webhook de type Slack). Sinon il est enregistré dans la base de candidats.

Le workflow n8n réessaie 3 fois en cas d'échec de l'extraction, puis envoie une alerte.

## Un choix : ne pas extraire certaines informations

Le schéma ne contient ni âge, ni photo, ni nationalité, ni situation familiale. Ces informations n'ont pas à entrer dans un tri de candidatures, et ne pas les extraire évite qu'elles servent plus tard sans qu'on s'en aperçoive.

## Lancer le projet

Il faut une clé API Anthropic.

```bash
cp .env.example .env     # puis mettre sa clé dans .env
docker compose up --build
```

- L'API répond sur http://localhost:8000 (documentation interactive sur `/docs`).
- n8n est sur http://localhost:5678 : importer `n8n/workflow.json` (menu « Import from file »), puis remplacer l'URL du webhook d'alerte dans les deux nœuds « Alerte ».

Sans Docker (Windows PowerShell ou Linux) :

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux : source .venv/bin/activate
pip install -r requirements-dev.txt
set ANTHROPIC_API_KEY=votre_cle  # Linux : export ANTHROPIC_API_KEY=...
uvicorn app.main:app --reload
```

Essayer avec un exemple :

```bash
curl -F "file=@samples/cv_dates_incoherentes.pdf" http://localhost:8000/extract
```

Les trois CV de `samples/` sont fictifs (personnes, entreprises et coordonnées inventées) :

| Fichier | Ce qu'il montre |
|---|---|
| `cv_ok.pdf` | profil cohérent, aucune alerte |
| `cv_dates_incoherentes.pdf` | une expérience qui se termine avant d'avoir commencé, donc `a_verifier` |
| `cv_incomplet.pdf` | pas d'email, donc `a_verifier` |

## Tests

```bash
pytest
```

Les tests n'appellent pas le modèle : il est remplacé par un faux. Ils vérifient les contrôles (dont la compétence inventée), la lecture des PDF, les erreurs de l'API et les nouvelles tentatives après des erreurs réseau.

## Choix et limites

- **Schéma imposé plutôt que texte libre** : le modèle répond via un appel d'outil avec un schéma, donc pas de réponse en prose à interpréter.
- **Contrôles en code, pas par le modèle** : les vérifications sont déterministes et testées.
- **Pas de contenu de CV dans les logs** : seulement le nombre d'expériences, le nombre d'alertes et la durée. Un CV est une donnée personnelle.
- **Les PDF scannés ne sont pas gérés** : sans texte, l'API répond 422. Un OCR serait la suite logique.
- **Mise en page** : l'extraction du texte d'un PDF à plusieurs colonnes peut mélanger l'ordre des lignes. Je n'ai testé que sur des CV simples.
- **Pas de mesure sur de vrais CV** : je n'ai testé que sur les exemples fictifs. Pour aller plus loin, il faudrait un jeu de CV annotés et un taux d'erreur par champ.
- **La base de candidats est un fichier SQLite de test.**

## Structure

```
app/            API (FastAPI), extraction par le modèle, contrôles, stockage de test
n8n/            workflow d'automatisation (retry, alertes)
samples/        CV fictifs
scripts/        génération des exemples
tests/          tests automatiques
```
