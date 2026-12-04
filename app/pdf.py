import io

from pypdf import PdfReader


class PdfSansTexte(Exception):
    pass


def lire_texte(contenu: bytes) -> str:
    texte = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(contenu)).pages)
    if not texte.strip():
        raise PdfSansTexte("PDF sans texte (scan ou image) : l'OCR n'est pas géré")
    return texte
