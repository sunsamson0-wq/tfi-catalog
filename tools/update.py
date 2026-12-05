"""
Run this after editing data/products.csv:
  1. Links product photos: a file named after the SKU in img/products/ (e.g. img/products/140060.jpg)
     is put into that product's `image` column automatically.
  2. Fills in missing translations (name_en / name_zh_hant / name_zh_hans / name_vi / name_ko / name_pa / name_es / keywords)
     for new rows by asking Claude. Rows that already have all four names are never touched.
  3. Rebuilds dist/tfi-catalog-standalone.html.

Usage:
  pip install anthropic
  ant auth login        # or: export ANTHROPIC_API_KEY=...
  python3 tools/update.py            # do everything
  python3 tools/update.py --no-ai    # only photos + standalone build
  python3 tools/update.py --redo 140060,144904C   # re-translate specific SKUs
"""
import csv, os, sys, json, argparse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRODUCTS = f"{ROOT}/data/products.csv"
NAME_COLS = ["name_en", "name_zh_hant", "name_zh_hans", "name_vi", "name_ko", "name_pa", "name_es"]
DLANGS = ["zh_hant", "zh_hans", "en", "vi", "ko", "pa", "es"]   # description languages
MODEL = "claude-opus-5-5"
BATCH = 30

def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f); return r.fieldnames, list(r)

def write_csv(path, cols, rows):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    os.replace(tmp, path)

def link_photos(rows):
    folder = f"{ROOT}/img/products"
    files = {}
    if os.path.isdir(folder):
        for fn in os.listdir(folder):
            stem, ext = os.path.splitext(fn)
            if ext.lower() in (".jpg", ".jpeg", ".png", ".webp"): files[stem.upper()] = f"img/products/{fn}"
    n = 0
    for r in rows:
        p = files.get(r["sku"].strip().upper())
        if p and r.get("image") != p:
            r["image"] = p; n += 1
    print(f"photos: {n} product(s) linked to a photo in img/products/")

SYSTEM = """You translate product names for TFI Foods, a frozen seafood and Asian grocery wholesaler in Calgary, Canada.
Customers are restaurant and grocery store owners: Hong Kong/Cantonese, Mainland Chinese, Taiwanese and Vietnamese.
Each product has a terse catalog code such as "SO-BT-EasyP-IQF" or "P/D-White-1A 10/4L".
Common abbreviations: SO shell-on; H/O head-on; PTO peeled tail-on; P/D peeled & deveined; CPD cooked peeled & deveined;
EZP/EasyP easy peel; BT black tiger; IQF individually quick frozen; Semi-IQF; VP vacuum packed; IVP individually vacuum packed;
H&G headed & gutted; WR/W/R whole round; GS gutted & scaled; SL/BL skinless/boneless; Clnd cleaned; Ckd cooked;
Bkn broken; FAS frozen at sea; NW net weight; (N) new; 1A/2A/3A/AAA grades; 6/4L = block of 6 x 4 lb.
Write, for each product:
- name_en: a clear, readable English name (e.g. "Black Tiger Shrimp, Shell-On, Easy Peel, IQF").
- name_zh_hant: Traditional Chinese, using the terms Hong Kong / Canadian Chinese grocers use (e.g. 黑虎蝦 帶殼 開背易剝 單凍).
  When a fish has several common Chinese names, put the main one first and another in brackets, e.g. 羅非魚（鯽魚）.
  Peeled & deveined shrimp (P/D, CPD) are called 蝦仁 / 虾仁 (e.g. 白蝦仁 單凍, 熟白蝦仁（碎）) — never write 去殼去腸.
- name_zh_hans: Simplified Chinese using Mainland terms (巧克力 not 朱古力, 草莓 not 士多啤梨, 金枪鱼, 酱油).
- name_vi: Vietnamese as used in Vietnamese markets (tôm sú, tôm thẻ, cá rô phi, mực ống…).
- name_ko: Korean as used in Korean markets and restaurants (새우, 오징어, 문어, 고등어…).
- name_pa: Punjabi in Gurmukhi script, plain words a Punjabi grocer uses; English loanwords in Gurmukhi are fine (ਝੀਂਗਾ, ਮੱਛੀ, ਫ਼ਿਲੇ).
- name_es: Latin American Spanish (camarón, calamar, pulpo, tilapia, filete…).
- keywords: other names people might search for, in any language, comma separated (may be empty).
Keep brand names, sizes and grade codes unchanged. Do not invent facts that are not in the code."""

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["items"], "properties": {"items": {"type": "array", "items": {
    "type": "object", "additionalProperties": False,
    "required": ["sku", *NAME_COLS, "keywords"],
    "properties": {k: {"type": "string"} for k in ["sku", *NAME_COLS, "keywords"]}}}}}

def translate(rows, todo, cats):
    try:
        import anthropic
    except ImportError:
        sys.exit("Please run:  pip install anthropic")
    client = anthropic.Anthropic()
    # a few finished rows as style examples
    examples = [r for r in rows if all(r.get(c) for c in NAME_COLS)][:: max(1, len(rows) // 25)][:25]
    ex_text = "\n".join(json.dumps({k: r[k] for k in ["description", "brand", *NAME_COLS]}, ensure_ascii=False) for r in examples)
    done = 0
    for i in range(0, len(todo), BATCH):
        chunk = todo[i:i + BATCH]
        items = [{"sku": r["sku"], "catalog_code": r["description"], "brand": r.get("brand", ""), "pack": r.get("pack", ""),
                  "size": r.get("size", ""), "category": cats.get(r.get("category", ""), r.get("category", "")),
                  "existing_english_name": r.get("name_en", "")} for r in chunk]
        prompt = (f"Examples of finished translations (match this style):\n{ex_text}\n\n"
                  f"Translate these {len(items)} products. Return one entry per sku.\n" + json.dumps(items, ensure_ascii=False))
        try:
            resp = client.beta.messages.create(
                model=MODEL, max_tokens=16000, system=SYSTEM,
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
                messages=[{"role": "user", "content": prompt}])
        except anthropic.AuthenticationError:
            sys.exit("Claude API sign-in missing. Run `ant auth login` or set ANTHROPIC_API_KEY, then try again.")
        except anthropic.RateLimitError:
            print("  rate limited - stopping; run again later to continue."); break
        except anthropic.APIStatusError as e:
            print(f"  API error {e.status_code}: {e.message} - skipping this batch"); continue
        except anthropic.APIConnectionError:
            print("  network error - stopping; run again to continue."); break
        if resp.stop_reason != "end_turn":
            print(f"  batch stopped early ({resp.stop_reason}) - skipping"); continue
        text = next(b.text for b in resp.content if b.type == "text")
        got = {x["sku"]: x for x in json.loads(text)["items"]}
        for r in chunk:
            x = got.get(r["sku"])
            if not x: continue
            for c in NAME_COLS:
                if not r.get(c) or r["sku"] in REDO: r[c] = x[c].strip()
            if not r.get("keywords"): r["keywords"] = x["keywords"].strip()
            done += 1
        print(f"  translated {min(i + BATCH, len(todo))}/{len(todo)}")
    return done

DESC_SYSTEM = """You write short product descriptions for TFI Foods' online catalog (frozen seafood and Asian groceries, Calgary).
Readers are supermarket and restaurant owners. For each product write ONE or TWO sentences: what it is, what makes it good
(quality, texture, convenience) and what dishes it suits. Do not mention pack sizes, prices or stock. No exaggerated claims.
Write zh_hant (Hong Kong / Canadian Chinese grocer wording, about 30-60 characters), zh_hans (Mainland wording),
en (15-35 words), vi (natural Vietnamese), ko (natural Korean), pa (Punjabi in Gurmukhi script) and es (Latin American Spanish)."""
DESC_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["items"], "properties": {"items": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["key", *DLANGS],
    "properties": {k: {"type": "string"} for k in ["key", *DLANGS]}}}}}
DESC_FILE = f"{ROOT}/data/descriptions.csv"

def describe_missing(rows, cats):
    """Write descriptions for about_keys that have none yet (or whose four texts were cleared)."""
    import anthropic
    dcols, drows = read_csv(DESC_FILE) if os.path.exists(DESC_FILE) else (["key", *DLANGS], [])
    have = {d["key"]: d for d in drows}
    todo = {}
    for r in rows:
        k = r.get("about_key")
        if k and (r.get("active") or "Y").upper() != "N" and not any((have.get(k) or {}).get(l) for l in ("zh_hant", "en")):
            todo.setdefault(k, r)
    if not todo: print("descriptions: none missing"); return
    print(f"writing {len(todo)} description(s) with Claude…")
    client = anthropic.Anthropic(); items = list(todo.items())
    for i in range(0, len(items), 25):
        chunk = [{"key": k, "name_en": r["name_en"], "name_zh": r["name_zh_hant"], "catalog_code": r["description"], "brand": r["brand"],
                  "category": cats.get(r["category"], r["category"])} for k, r in items[i:i + 25]]
        try:
            resp = client.beta.messages.create(model=MODEL, max_tokens=16000, system=DESC_SYSTEM,
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                output_config={"effort": "medium", "format": {"type": "json_schema", "schema": DESC_SCHEMA}},
                messages=[{"role": "user", "content": "Write descriptions for these products. Return one entry per key.\n" + json.dumps(chunk, ensure_ascii=False)}])
        except anthropic.APIError as e:
            print(f"  stopped: {e}"); break
        if resp.stop_reason != "end_turn": print(f"  batch stopped early ({resp.stop_reason})"); continue
        for x in json.loads(next(b.text for b in resp.content if b.type == "text"))["items"]:
            if x["key"] in todo: have[x["key"]] = {c: x.get(c, "").strip() for c in ("key", *DLANGS)}
        print(f"  described {min(i + 25, len(items))}/{len(items)}")
    dcols = dcols + [c for c in DLANGS if c not in dcols]
    write_csv(DESC_FILE, dcols, list(have.values()))

REDO = set()
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-ai", action="store_true")
    ap.add_argument("--redo", default="")
    a = ap.parse_args()
    REDO.update(s.strip().upper() for s in a.redo.split(",") if s.strip())
    cols, rows = read_csv(PRODUCTS)
    for c in ["sku", "category", "also_in", "brand", "description", "pack", "size", "sell_unit", *NAME_COLS, "keywords", "about_key", "image", "active", "is_new", "featured", "promo", "audience", "cuisines"]:
        if c not in cols: cols.append(c)
    seen = set()
    for r in rows:
        r["sku"] = (r.get("sku") or "").strip()
        if r["sku"].upper() in seen: print(f"WARNING: SKU {r['sku']} appears more than once")
        seen.add(r["sku"].upper())
        if not r.get("active"): r["active"] = "Y"
    _, catrows = read_csv(f"{ROOT}/data/categories.csv")
    cats = {c["id"]: c["name_en"] for c in catrows}
    for r in rows:
        if r.get("sku") and r.get("category") not in cats:
            print(f"WARNING: SKU {r['sku']} has unknown category '{r.get('category')}' (see data/categories.csv)")
    link_photos(rows)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from classify_audience import classify
    from about_keys import about_key
    from tag_cuisines import tags as cuisine_tags
    for r in rows:
        if r["sku"] and not r.get("audience"):          # a new row: suggest customer type and restaurant types
            r["audience"] = classify(r)
            if not r.get("cuisines"): r["cuisines"] = cuisine_tags(r)
        if r["sku"] and not r.get("about_key"): r["about_key"] = about_key(r)
    todo = [r for r in rows if r["sku"] and (r["sku"].upper() in REDO or not all(r.get(c) for c in NAME_COLS))]
    if todo and not a.no_ai:
        print(f"translating {len(todo)} product(s) with Claude…")
        translate(rows, todo, cats)
    elif todo:
        print(f"{len(todo)} product(s) still need translations (run without --no-ai)")
    else:
        print("translations: all products already translated")
    write_csv(PRODUCTS, cols, rows)
    if not a.no_ai:
        try: describe_missing(rows, cats)
        except ImportError: pass
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_standalone; build_standalone.build()

if __name__ == "__main__":
    main()
