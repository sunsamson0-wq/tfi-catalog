"""Build dist/tfi-catalog-standalone.html: one file with data, photos and the PDF library inside.
Handy for previewing or sending around; the normal app is index.html + data/ + img/."""
import os, re, json, base64, mimetypes
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def build():
    html = open(f"{ROOT}/index.html", encoding="utf-8").read()
    embed = {}
    for p in ("data/products.csv", "data/categories.csv", "data/groups.csv", "data/descriptions.csv", "data/settings.json", "data/cuisines.csv"):
        if os.path.exists(f"{ROOT}/{p}"): embed[p] = open(f"{ROOT}/{p}", encoding="utf-8-sig").read()
    imgs = {}
    for p in ("img/tfi-logo.png",):   # order-form logo
        if os.path.exists(f"{ROOT}/{p}"):
            imgs[p] = "data:image/png;base64," + base64.b64encode(open(f"{ROOT}/{p}", "rb").read()).decode()
    for m in re.finditer(r'(?m)(img/[^",\r\n]+\.(?:jpe?g|png|webp|gif))', embed["data/products.csv"]):
        p = m.group(1)
        if p in imgs or not os.path.exists(f"{ROOT}/{p}"): continue
        mt = mimetypes.guess_type(p)[0] or "image/jpeg"
        imgs[p] = f"data:{mt};base64," + base64.b64encode(open(f"{ROOT}/{p}", "rb").read()).decode()
    jspdf = open(f"{ROOT}/vendor/jspdf.umd.min.js", encoding="utf-8").read().replace("</script", "<\\/script")
    data = ("<script>window.__EMBED=" + json.dumps(embed, ensure_ascii=False).replace("</", "<\\/") +
            ";window.__IMG=" + json.dumps(imgs) + ";</script>\n")
    html = html.replace('<script src="vendor/jspdf.umd.min.js"></script>', data + "<script>" + jspdf + "</script>")
    form = open(f"{ROOT}/orderform.js", encoding="utf-8").read().replace("</script", "<\\/script")
    html = html.replace('<script src="orderform.js"></script>', "<script>" + form + "</script>")
    os.makedirs(f"{ROOT}/dist", exist_ok=True)
    out = f"{ROOT}/dist/tfi-catalog-standalone.html"
    open(out, "w", encoding="utf-8").write(html)
    print(f"standalone: {out} ({os.path.getsize(out)//1024} KB, {len(imgs)} images)")

if __name__ == "__main__":
    build()
