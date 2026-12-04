"""Suggest the `audience` column (retail / restaurant / both) from category, pack size and wording.
Only fills rows whose `audience` is empty, unless --all is given. Review the result in the admin page."""
import csv, re, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = f"{ROOT}/data/products.csv"
TO_KG = {"G": 0.001, "GM": 0.001, "KG": 1, "LB": 0.4536, "LBS": 0.4536, "OZ": 0.02835, "ML": 0.001, "L": 1, "LIT": 1, "GAL": 3.785}

def unit_kg(pack):
    """Weight/volume of the unit a shop or kitchen handles (the inner pack), in kg; None if unknown."""
    s = re.split(r"\(", (pack or "").upper())[0]
    nums = re.findall(r"(\d+(?:\.\d+)?)\s*(KG|GM|G|LBS|LB|OZ|ML|LIT|L|GAL)\b", s)
    if not nums: return None
    v, u = nums[-1]; w = float(v) * TO_KG[u]
    m = re.match(r"\s*\d+\s*/\s*(\d+)\s*(?:PCS?|PC)?\s*/\s*\d", s)      # e.g. 10/40/25 G -> one bag holds 40 x 25 g
    if m and w <= 0.1 and not re.search(r"(PK|TRAY|BAG|BOTTLE)", s): w *= float(m.group(1))   # only when the last figure is a single piece
    return w

RETAIL_ONLY_CATS = {"confectionery", "ice-bars", "drinks", "seafood-snacks", "herring", "meal-kits"}
PANTRY = {"sauces", "dry-goods", "sushi-supplies", "rice", "noodles"}
READY = {"breaded", "dumplings", "skewers", "fish-balls", "spring-rolls", "fish-cakes", "paratha", "pancakes"}

def classify(r):
    d = (r["description"] + " " + r["pack"]).upper(); cat = r["category"]; w = unit_kg(r["pack"])
    if re.search(r"TAKE-OUT|FOOD SE|\bBULK\b|-BULK|500/8 G|FORTUNE|-CD\b|SKEWERS-(ILLEX|GIGAS|TODARODES)|TENTACLES-SKEWERS|FISH-JELLY", d): return "restaurant"
    if "RETAIL" in d: return "retail"
    if cat == "noodles" and re.match(r"(NOODLE|RICE-NOODLE|VERMICELLI|PORRIDGE|BEAN-THREAD|BROWN-RICE)", r["description"].upper()): return "retail"
    if cat in RETAIL_ONLY_CATS or r["description"].upper().startswith("FRIED-RICE"):
        return "restaurant" if (w or 0) > 2 else "retail"
    if cat == "sushi-supplies": return "both" if (w is not None and w <= 1.2) else "restaurant"
    if cat == "rice" and re.match(r"RICE-(FRAGRANT|BROWN|GLUTINOUS|RED|BERRY|CALROSE)", r["description"].upper()): return "both"
    if cat in PANTRY: return "both" if (w is None or w <= 1.5) else "restaurant"
    if cat in READY: return "both" if (w is None or w <= 1.5) else "restaurant"
    return "both"   # seafood, meat & poultry: supermarkets sell at the counter, restaurants cook

if __name__ == "__main__":
    allrows = "--all" in sys.argv
    f = open(P, encoding="utf-8-sig"); rd = csv.DictReader(f); fields = rd.fieldnames; rows = list(rd); f.close()
    if "audience" not in fields: fields.insert(fields.index("promo") + 1 if "promo" in fields else len(fields), "audience")
    n = 0
    for r in rows:
        if allrows or not r.get("audience"):
            r["audience"] = classify(r); n += 1
    with open(P, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    print(f"classified {n} rows")
