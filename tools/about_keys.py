"""Which shared description (about_key) a product uses.
Same product in different sizes / packs / grades shares one key; snack & dessert flavours share their product line."""
import re
DROP = r"(IQF|Semi-IQF|Vacuum Packed|Vacuum Tray|Vacuum Packed Bag|Individually Vacuum Packed|Individually Wrapped|Bag|Box|Boxed|Tray|Bulk|Shatter Pack|Block|Frozen|Frozen at Sea|Retail Pack|Retail Box|Printed Bag|Plain Bag|Food Service|New Package|New|Red Tape|MSC|Ocean Wise|BAP.*|Net Weight.*|Grade.*|Top Grade.*|with Rider Card|with Label)"
LINE_CATS = {"confectionery", "ice-bars", "drinks", "seafood-snacks", "noodles", "fish-balls"}   # flavours share one text

def about_key(r):
    cat = r.get("category", "")
    code = r.get("description", "")
    if cat in LINE_CATS:
        toks = [t for t in re.split(r"[-\s]+", re.sub(r"\(.*?\)", "", code)) if t]
        head = "-".join(toks[:2] if toks and toks[0].upper() in {"ICE", "DESSERT", "CAKE", "PUFF", "RICE", "SQUID", "COFFEE", "KONJAC", "GLUTINOUS", "INSTANT", "ROLL", "CREPE", "SANDWICH", "COOKIES", "BREAD", "BUN", "MILK", "TEA", "DRINK", "BAR", "EGG", "RICE-NOODLE", "NOODLE", "FISH", "CUTTLEFISH", "SHRIMP", "PRAWN"} else toks[:1])
        return f"{cat}:{r.get('brand','').strip()}:{head.upper()}"
    n = r.get("name_en", "") or code
    n = re.sub(r"\s*\((?:\d|New|N\b|Red|W\)|AR|C\)|[0-9].*?)\)", "", n)
    parts = [p.strip() for p in n.split(",")]
    keep = [parts[0]] + [p for p in parts[1:] if not re.fullmatch(DROP, p, re.I)
                         and not re.search(r"\d+\s*(pcs|g|lb|kg|oz|×)|block|sticker|net weight|grade", p, re.I)]
    s = re.sub(r"\s*\(.*?(pcs|lb|kg|g|cm|×).*?\)", "", ", ".join(keep), flags=re.I).strip(" ,")
    return s
