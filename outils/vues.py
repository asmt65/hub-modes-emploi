"""Repère les images d'un PDF (captures et icônes) et donne leurs coordonnées pour le champ « vues » de la fiche.

    python3 outils/vues.py <slug> [dossier_planches]

Pour chaque page publiée : liste des images avec un identifiant proposé
(captures : « 7a », « 7b »… ; icônes : « i7-1 », « i7-2 »…) et leurs coordonnées
en fractions de l'image publiée (docs/<slug>/pNN.webp, après rognage).
Écrit dans docs/../vues-<slug>.json la table complète, et des planches PNG
(icônes numérotées, pages avec cadres) dans le dossier indiqué, pour les regarder.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pdfplumber
from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import construire as c  # noqa: E402

SEUIL_ICONE = 0.0035  # aire (fraction de page) sous laquelle une image est une icône


def boite_publiee(png):
    """Reproduit le recadrage de construire.py : renvoie (x0, y0, largeur, hauteur) en pixels du rendu."""
    im = Image.open(png).convert("RGB")
    L, H = im.size
    haut = int(c.HAUT * H)
    im = im.crop((0, haut, L, int((1 - c.BAS) * H)))
    fond = Image.new("RGB", im.size, "white")
    b = ImageChops.difference(im, fond).point(lambda v: 255 if v > 18 else 0).getbbox()
    if not b:
        return None
    m = round(14 * c.ECHELLE)
    x0, y0 = max(0, b[0] - m), max(0, b[1] - m)
    x1, y1 = min(im.width, b[2] + m), min(im.height, b[3] + m)
    return x0, y0 + haut, x1 - x0, y1 - y0


def main():
    slug = sys.argv[1]
    planches = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(tempfile.mkdtemp())
    planches.mkdir(parents=True, exist_ok=True)
    pdf_path = c.CONTENU / slug / "source.pdf"
    table = {}
    icones = []
    with tempfile.TemporaryDirectory() as tmp, pdfplumber.open(pdf_path) as pdf:
        subprocess.run(["pdftoppm", "-r", str(c.DPI), "-png", str(pdf_path), f"{tmp}/p"], check=True)
        rendus = sorted(Path(tmp).glob("p-*.png"))
        for page in pdf.pages:
            n = page.page_number
            boite = boite_publiee(rendus[n - 1])
            if not boite:
                continue
            bx, by, bw, bh = boite
            k = c.DPI / 72
            rendu = Image.open(rendus[n - 1]).convert("RGB")
            imgs = sorted(page.images, key=lambda i: (round(i["top"]), i["x0"]))
            lettre, num = 0, 0
            for im in imgs:
                aire = (im["x1"] - im["x0"]) * (im["bottom"] - im["top"]) / (page.width * page.height)
                if aire < 0.00002:
                    continue
                f = [(im["x0"] * k - bx) / bw, (im["top"] * k - by) / bh, (im["x1"] * k - bx) / bw, (im["bottom"] * k - by) / bh]
                f = [round(min(1, max(0, v)), 4) for v in f]
                if aire < SEUIL_ICONE:
                    num += 1
                    ident = f"i{n}-{num}"
                    icones.append((ident, rendu.crop((int(im["x0"] * k), int(im["top"] * k), int(im["x1"] * k), int(im["bottom"] * k)))))
                else:
                    ident = f"{n}{'abcdefghijklmnopqrstuvwxyz'[lettre]}"
                    lettre += 1
                table[ident] = [n] + f
            # planche de la page publiée avec les cadres
            pub = c.DOCS / slug / f"p{n:02d}.webp"
            if pub.exists():
                vue = Image.open(pub).convert("RGB")
                d = ImageDraw.Draw(vue)
                for ident, v in table.items():
                    if v[0] != n:
                        continue
                    x0, y0, x1, y1 = v[1] * vue.width, v[2] * vue.height, v[3] * vue.width, v[4] * vue.height
                    d.rectangle([x0, y0, x1, y1], outline="red", width=4)
                    d.text((x0 + 4, y0 + 2), ident, fill="red")
                vue.thumbnail((900, 1300))
                vue.save(planches / f"page{n:02d}.png")
    # planche des icônes
    if icones:
        cols, case = 8, 150
        rangs = (len(icones) + cols - 1) // cols
        pl = Image.new("RGB", (cols * case, rangs * (case + 22)), "white")
        d = ImageDraw.Draw(pl)
        for i, (ident, ic) in enumerate(icones):
            ic.thumbnail((case - 10, case - 10))
            x, y = (i % cols) * case, (i // cols) * (case + 22)
            pl.paste(ic, (x + 5, y + 5))
            d.text((x + 5, y + case + 4), ident, fill="red")
        pl.save(planches / "icones.png")
    sortie = planches / f"vues-{slug}.json"
    sortie.write_text(json.dumps(table, ensure_ascii=False, indent=0))
    for ident, v in table.items():
        print(ident, v)
    print("planches :", planches)


if __name__ == "__main__":
    main()
