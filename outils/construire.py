#!/usr/bin/env python3
"""Reconstruit le hub à partir du dossier contenu/.

Pour chaque contenu/<slug>/ (fiche.json + source.pdf) :
  - rend les pages du PDF en images (docs/<slug>/pNN.webp), masques appliqués ;
  - extrait le texte de chaque page pour la recherche ;
puis écrit data.js, lu par index.html.

Usage : python3 outils/construire.py            (tout)
        python3 outils/construire.py <slug>     (ne re-rend que les images de ce document)
Outils requis : pdftoppm, pdftotext (poppler), Pillow.
"""
import html, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter

RACINE = Path(__file__).resolve().parent.parent
CONTENU, DOCS = RACINE / "contenu", RACINE / "docs"
DPI, LARGEUR_MAX = 220, 2000  # résolution proche de celle des captures collées dans les documents
ECHELLE = DPI / 120  # le flou et la marge ont été réglés à 120 DPI
HAUT, BAS = 0.028, 0.038  # en-tête et pied d'impression du navigateur, retirés


def texte_brut(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def rogner(im):
    """Retire les marges blanches autour du contenu, en gardant un petit bord."""
    fond = Image.new("RGB", im.size, "white")
    boite = ImageChops.difference(im, fond).point(lambda v: 255 if v > 18 else 0).getbbox()
    if not boite:
        return None
    b = round(14 * ECHELLE)
    return im.crop((max(0, boite[0] - b), max(0, boite[1] - b), min(im.width, boite[2] + b), min(im.height, boite[3] + b)))


def retoucher(im, r):
    """Retouches d'une page déjà rognée (fractions de l'image finale).

    « caches » : zones [x0, y0, x1, y1] recouvertes d'un aplat de leur couleur dominante ;
    « coupes » : bandes horizontales [y0, y1] retirées de la page.
    """
    L, H = im.size
    for x0, y0, x1, y1 in r.get("caches", []):
        zone = (int(x0 * L), int(y0 * H), int(x1 * L), int(y1 * H))
        morceau = im.crop(zone)
        im.paste(max(morceau.getcolors(morceau.width * morceau.height))[1], zone)
    for y0, y1 in sorted(r.get("coupes", []), reverse=True):
        a, b = int(y0 * H), int(y1 * H)
        neuf = Image.new("RGB", (L, im.height - (b - a)), "white")
        neuf.paste(im.crop((0, 0, L, a)), (0, 0))
        neuf.paste(im.crop((0, b, L, im.height)), (0, a))
        im = neuf
    return im


def placer_vues(slug, fiche, essentiel):
    """Remplace chaque repère [[id]] ou [[id|légende]] par la capture, découpée dans l'image publiée de la page.

    « vues » de la fiche : {id: [page, x0, y0, x1, y1]}, en fractions de l'image publiée (masques déjà appliqués).
    [[.id]] insère une petite icône dans la ligne.
    """
    def remplacer(m):
        ident, _, legende = m[1].partition("|")
        icone, ident = ident.startswith("."), ident.lstrip(".")
        n, x0, y0, x1, y1 = fiche["vues"][ident]
        im = Image.open(DOCS / slug / f"p{n:02d}.webp").convert("RGB")
        # Largeur d'affichage : une petite capture ne doit pas être agrandie jusqu'à devenir floue.
        largeur = round((x1 - x0) * im.width / (1.5 if im.width > 1100 else 1))
        im = im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height)))
        nom = f"docs/{slug}/v-{ident}.webp"
        im.save(RACINE / nom, "WEBP", quality=88, method=6)
        alt = html.escape(legende or "Capture d'écran", quote=True)
        img = f'<img loading="lazy" width="{im.width}" height="{im.height}" src="{nom}" alt="{"" if icone else alt}">'
        if icone:
            return img.replace("<img ", '<img class="icone" ')
        if im.width > 700 or largeur > 450:
            img = f'<button type="button" class="page" style="max-width:{largeur}px" data-img="{nom}" aria-label="Agrandir : {alt}">{img}</button>'
        else:
            img = f'<span class="page petite" style="max-width:{largeur}px">{img}</span>'
        return f'<figure>{img}{f"<figcaption>{legende}</figcaption>" if legende else ""}</figure>'
    h = re.sub(r"\[\[([^\]]+)\]\]", remplacer, essentiel).replace("« ", "«\u00a0").replace(" »", "\u00a0»")
    return re.sub(r"<li>((?:(?!</?li>|<figure).)+)<figure", r'<li><span class="texte">\1</span><figure', h, flags=re.S)


def sans_vues(essentiel):
    return texte_brut(re.sub(r"\[\[[^\]]+\]\]", " ", essentiel))


def rendre_pages(slug, fiche, pages):
    sortie = DOCS / slug
    if sortie.exists():
        shutil.rmtree(sortie)
    sortie.mkdir(parents=True)
    pdf = CONTENU / slug / "source.pdf"
    dims = {}
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", str(DPI), "-png", str(pdf), f"{tmp}/p"], check=True)
        rendus = sorted(Path(tmp).glob("p-*.png"))
        for n in pages:
            im = Image.open(rendus[n - 1]).convert("RGB")
            L, H = im.size
            for x0, y0, x1, y1 in fiche.get("masques", {}).get(str(n), []):
                zone = (int(x0 * L), int(y0 * H), int(x1 * L), int(y1 * H))
                morceau = im.crop(zone)
                if y1 - y0 < 0.02:  # un champ ou une ligne : aplat, rien ne reste devinable
                    im.paste(max(morceau.getcolors(morceau.width * morceau.height))[1], zone)
                else:
                    im.paste(morceau.filter(ImageFilter.GaussianBlur(14 * ECHELLE)), zone)
            im = rogner(im.crop((0, int(HAUT * H), L, int((1 - BAS) * H))))
            if im is None:
                continue
            if im.width > LARGEUR_MAX:
                im = im.resize((LARGEUR_MAX, round(im.height * LARGEUR_MAX / im.width)), Image.LANCZOS)
            im = retoucher(im, fiche.get("retouches", {}).get(str(n), {}))
            im.save(sortie / f"p{n:02d}.webp", "WEBP", quality=86, method=6)
            dims[n] = [im.width, im.height]
    if fiche.get("pdf_telechargeable"):
        copier_sans_proprietes(pdf, sortie / "original.pdf")
    return dims


def copier_sans_proprietes(pdf, cible):
    """Copie le PDF sans ses propriétés : elles contiennent souvent le nom du rédacteur."""
    from pypdf import PdfWriter
    copie = PdfWriter(clone_from=str(pdf))
    copie.metadata = None
    copie.root_object.pop("/Metadata", None)
    copie.compress_identical_objects()
    copie.write(str(cible))


def dims_existantes(slug):
    return {int(f.stem[1:]): list(Image.open(f).size) for f in sorted((DOCS / slug).glob("p*.webp"))}


def textes_pages(slug):
    brut = subprocess.run(["pdftotext", "-layout", str(CONTENU / slug / "source.pdf"), "-"], check=True, capture_output=True, text=True).stdout
    pages = brut.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    propre = []
    for p in pages:
        lignes = [l.strip() for l in p.splitlines()]
        lignes = [l for l in lignes if l and not re.match(r"^(https?://\S+\s+\d+/\d+|\d{2}/\d{2}/\d{4} \d{2}:\d{2}\b.*)$", l)]
        propre.append(re.sub(r"\s+", " ", " ".join(lignes)))
    return propre


def main():
    cible = sys.argv[1] if len(sys.argv) > 1 else None
    docs = []
    # Les source.pdf ne sont pas versionnés : sans PDF, on garde l'entrée déjà publiée dans data.js.
    anciens = {}
    if (RACINE / "data.js").exists():
        brut = (RACINE / "data.js").read_text(encoding="utf-8").strip()
        anciens = {d["slug"]: d for d in json.loads(brut[len("window.HUB="):].rstrip(";"))["docs"]}
    for dossier in sorted(CONTENU.iterdir()):
        if not (dossier / "fiche.json").exists():
            continue
        slug = dossier.name
        if not (dossier / "source.pdf").exists():
            if slug in anciens:
                # Sans PDF, on garde les images et le texte de recherche des pages, mais on suit la fiche.
                fiche = json.loads((dossier / "fiche.json").read_text(encoding="utf-8"))
                doc, avant = anciens[slug], {c["id"]: c for c in anciens[slug]["chapitres"]}
                dims = dims_existantes(slug)
                doc |= {k: fiche.get(k) for k in ("titre", "icone", "resume", "logiciel", "thematique", "publics", "version", "date", "note")}
                doc["chapitres"] = []
                for c in fiche["chapitres"]:
                    neuf, vieux = c["titre"] + " " + sans_vues(c["essentiel"]), avant.get(c["id"], {}).get("recherche", "")
                    doc["chapitres"].append({
                        "id": c["id"], "titre": c["titre"], "icone": c.get("icone", ""), "essentiel": placer_vues(slug, fiche, c["essentiel"]),
                        "pages": [{"n": n, "l": dims[n][0], "h": dims[n][1]} for n in c["pages"] if n in dims],
                        "recherche": vieux if neuf in vieux else neuf + " " + vieux,
                    })
                docs.append(doc)
                print(f"{slug} : PDF absent, images existantes conservées")
            else:
                print(f"{slug} : PDF absent et jamais publié, ignoré")
            continue
        fiche = json.loads((dossier / "fiche.json").read_text(encoding="utf-8"))
        pages = sorted({n for c in fiche["chapitres"] for n in c["pages"]})
        if not fiche.get("captures", True):
            if (DOCS / slug).exists():
                shutil.rmtree(DOCS / slug)
            dims = {}
        elif cible in (None, slug) or not (DOCS / slug).exists():
            dims = rendre_pages(slug, fiche, pages)
        else:
            dims = dims_existantes(slug)
        textes = textes_pages(slug)
        chapitres = [{
            "id": c["id"], "titre": c["titre"], "icone": c.get("icone", ""), "essentiel": placer_vues(slug, fiche, c["essentiel"]),
            "pages": [{"n": n, "l": dims[n][0], "h": dims[n][1]} for n in c["pages"] if n in dims],
            "recherche": (c["titre"] + " " + sans_vues(c["essentiel"]) + " " + " ".join(textes[n - 1] for n in c["pages"] if n <= len(textes))),
        } for c in fiche["chapitres"]]
        docs.append({k: fiche.get(k) for k in ("titre", "icone", "resume", "logiciel", "thematique", "publics", "version", "date", "note")}
                    | {"slug": slug, "pdf": bool(fiche.get("pdf_telechargeable")), "nbPages": len(textes), "chapitres": chapitres})
        print(f"{slug} : {len(chapitres)} chapitres, {len(dims)} images")
    docs.sort(key=lambda d: d["date"], reverse=True)
    (RACINE / "data.js").write_text("window.HUB=" + json.dumps({"docs": docs}, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"data.js : {len(docs)} document(s)")


if __name__ == "__main__":
    main()
