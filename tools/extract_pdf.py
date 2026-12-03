"""One-off: extract SKU rows + product photos from the TFI catalog PDF.
Usage: python3 extract_pdf.py catalog.pdf  -> writes ../data/_extracted.json and ../img/*.jpg"""
import sys, json, re, io, os
import pdfplumber, pymupdf
from PIL import Image

PDF = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "img", "catalog")
pl = pdfplumber.open(PDF)
mu = pymupdf.open(PDF)

def clean(s): return re.sub(r"\s+", " ", (s or "")).strip()

def save_img(xref):
    fn = f"p{xref}.jpg"
    path = os.path.join(IMG, fn)
    if os.path.exists(path): return fn
    pix = pymupdf.Pixmap(mu, xref)
    if pix.alpha or pix.n > 3:
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix) if pix.colorspace and pix.colorspace.n != 3 else pix
    info = mu.extract_image(xref)
    smask = info.get("smask")
    im = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGBA")
    if smask:
        m = pymupdf.Pixmap(mu, smask)
        mask = Image.open(io.BytesIO(m.tobytes("png"))).convert("L").resize(im.size)
        im.putalpha(mask)
    bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im.split()[3])
    bg.thumbnail((480, 480))
    bg.save(path, "JPEG", quality=72, optimize=True)
    return fn

rows = []
for pi, p in enumerate(pl.pages, 1):
    words = p.extract_words(extra_attrs=["size"])
    title = clean(" ".join(w["text"] for w in sorted([w for w in words if w["size"] > 20], key=lambda w: (round(w["top"]), w["x0"]))))
    heads = [(w["top"], w) for w in words if 13 < w["size"] <= 20]
    # group subheads by line
    lines = {}
    for top, w in heads: lines.setdefault(round(top), []).append(w["text"])
    sublines = sorted((t, " ".join(v)) for t, v in lines.items())
    imgs = [x for x in mu[pi-1].get_image_info(xrefs=True)
            if not (x["bbox"][1] < 75 and x["bbox"][0] > 470)  # header logo
            and (x["bbox"][2]-x["bbox"][0])*(x["bbox"][3]-x["bbox"][1]) < 0.8*595*842
            and x["xref"]]
    for t in p.find_tables():
        x0, top, x1, bot = t.bbox
        sub = ""
        for lt, txt in sublines:
            if lt < top and len(txt) < 40: sub = txt
        best = None
        if imgs:
            cy = (top + bot) / 2
            best = min(imgs, key=lambda m: abs((m["bbox"][1]+m["bbox"][3])/2 - cy))
        img = save_img(best["xref"]) if best else ""
        for r in t.extract():
            r = [clean(c) for c in r]
            if not r[0]: continue
            rows.append(dict(page=pi, title=title or (sublines[0][1] if sublines else ""), sub=sub,
                             sku=r[0].replace(" ", ""), brand=r[1], desc=r[2], pack=r[3] if len(r) > 3 else "",
                             size=r[4] if len(r) > 4 else "", unit=r[5] if len(r) > 5 else "", img=img))
json.dump(rows, open(os.path.join(ROOT, "tools", "_extracted.json"), "w"), ensure_ascii=False, indent=1)
print(len(rows), "rows;", len(os.listdir(IMG)), "images")
