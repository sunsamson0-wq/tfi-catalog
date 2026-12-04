"""Suggest which restaurant types (data/cuisines.csv) each product suits; writes the `cuisines` column of products.csv.

Rules are (category, regex on the product's names/keywords/catalog code). Only restaurant/both products are tagged.
  python3 tools/tag_cuisines.py            # fill rows whose `cuisines` is empty (keeps your edits)
  python3 tools/tag_cuisines.py --all      # recompute every row from the rules
"""
import csv, re, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANY = None
RULES = {
 "cantonese": [("black-tiger", ANY), ("white-shrimp", "蝦仁|牡丹蝦"), ("scallops", "^(?!.*(煙肉|芝士|仿|香辣)).*(帶子|扇貝)"), ("crab", "^(?!.*仿)"),
   ("lobster", ANY), ("abalone", ANY), ("sea-cucumber", ANY), ("sea-bass", ANY), ("sole", "龍脷"), ("cod", "銀鱈"),
   ("other-fish-1", "鯧|鯇|鯪魚柳|門鱔|紅衫|沙鯭"), ("other-fish-2", "金鯧|生魚|鱘|大頭魚"), ("clams", "蟶|蜆|青口|海螺"),
   ("squid", "魷魚筒|魷魚花"), ("cuttlefish", ANY), ("meat-poultry", ANY), ("frog-legs", ANY), ("fish-cakes", "魚膠"),
   ("dry-goods", "蝦米|冬菇|鹹蛋黃|腰果"), ("sauces", "蠔油|生抽|老抽|XO|蒸魚|料酒|海鮮醬|辣椒豉油|滷水|醉雞")],
 "dimsum": [("dumplings", ANY), ("spring-rolls", "春卷|鴨餅"), ("fish-balls", "魚蛋|墨魚丸|蝦丸|荔枝蝦球"), ("fish-cakes", ANY),
   ("white-shrimp", "蝦仁"), ("scallops", "帶子碎|帶子（|海灣帶子"), ("meat-poultry", "金錢肚|牛百葉"), ("squid-tentacles", "^魷魚鬚"),
   ("other-fish-1", "鯪魚"), ("sole", "龍脷魚柳"), ("rice", "糯米"), ("dry-goods", "撻皮|酥皮|鹹蛋黃|吉利丁|粟粉|生粉"),
   ("sauces", "蠔油|生抽|老抽|XO")],
 "vietnamese": [("rice", "米紙|米粉|河粉|香米"), ("spring-rolls", "越南春卷|春卷皮|蔬菜春卷"), ("white-shrimp", ANY), ("basa", ANY),
   ("tilapia", ANY), ("other-fish-2", "虱目|金鯧|生魚"), ("frog-legs", ANY), ("squid", "魷魚"), ("meat-poultry", "金錢肚|牛百葉"),
   ("fish-balls", "魚丸|魚蛋|墨魚丸|蝦丸"), ("clams", "蜆|青口|海螺"), ("skewers", "香茅"),
   ("sauces", "Sriracha|海鮮醬|蒜蓉辣椒|特辣|油蔥|椰漿")],
 "japanese": [("sushi-supplies", ANY), ("masago", ANY), ("tuna", ANY), ("salmon", "^(?!.*煙燻虹鱒)"), ("eel-ling", "鰻魚"),
   ("scallops", "北海道|日本帶子|帶子（|^帶子"), ("nobashi", ANY), ("argentine-shrimp", ANY), ("white-shrimp", "牡丹蝦"),
   ("breaded", "天婦羅|蝴蝶炸蝦"), ("crawfish", "蟹柳|雪蟹肉"), ("octopus", ANY), ("clams", "北寄貝"),
   ("mackerel", "一夜干|味噌|醋漬|竹筴|青花魚"), ("pollock-halibut", "油甘魚|多寶魚"), ("cod", "銀鱈"), ("squid", "Surume|日本魷魚"),
   ("dumplings", "日式"), ("sauces", "照燒|味醂|Kikkoman|萬字|鰻魚汁|明太子")],
 "hotpot": [("fish-balls", ANY), ("fish-cakes", ANY), ("dumplings", "水餃|雲吞"), ("white-shrimp", "^白蝦 帶|^白蝦（|^白蝦 "), ("argentine-shrimp", ANY),
   ("squid", "魷魚筒|魷魚圈|小魷魚"), ("cuttlefish", "片|條|劏淨|墨魚仔"), ("squid-tentacles", "^魷魚鬚|箭魷"), ("octopus", "^八爪|熟八爪"),
   ("clams", ANY), ("scallops", "^(?!.*(煙肉|芝士|仿|香辣)).*(帶子|扇貝)"), ("crab", "雪蟹腳|帝王蟹腳"), ("crawfish", "蟹柳"),
   ("meat-poultry", "牛百葉|金錢肚"), ("basa", "巴沙魚柳"), ("other-fish-2", "生魚片"), ("frog-legs", ANY), ("sauces", "蒜蓉辣椒|特辣")],
 "takeout": [("breaded", ANY), ("spring-rolls", ANY), ("dumplings", "餃|燒賣|雲吞"), ("white-shrimp", "蝦仁"), ("squid", "魷魚圈|魷魚花"),
   ("basa", ANY), ("pollock-halibut", "青鱈"), ("scallops", "海灣帶子"), ("skewers", ANY), ("crawfish", "蟹柳|炸蟹鉗"),
   ("pancakes", ANY), ("rice", "香米"), ("confectionery", "幸運籤"), ("dry-goods", "粟粉|生粉|腰果"),
   ("sauces", "蠔油|生抽|老抽|海鮮醬|Sriracha|甜豉油|味精|萬用醃料")],
 "thai": [("white-shrimp", ANY), ("black-tiger", "蝦仁|開背"), ("squid", "魷魚"), ("tilapia", ANY), ("basa", ANY), ("clams", "青口|蜆"),
   ("other-fish-2", "金鯧|虱目"), ("skewers", "沙嗲|香茅|咖喱"), ("spring-rolls", "泰式|蔬菜春卷|春卷皮"), ("fish-cakes", "炸魚餅|魚膠"),
   ("rice", "香米|糯米"), ("paratha", "抓餅"), ("ice-bars", "泰式奶茶"),
   ("sauces", "椰漿|Sriracha|馬拉盞|仁當|海南雞|炒粿條|辣椒|蒜蓉辣椒")],
 "korean": [("squid", "魷魚"), ("octopus", "八爪|章魚"), ("clams", "蜆|青口|海螺|蟶"), ("mackerel", "鯖魚|青花魚"),
   ("pollock-halibut", "青鱈|黑線鱈"), ("dumplings", "泡菜|韭菜|豬肉"), ("pancakes", ANY), ("white-shrimp", "^白蝦"),
   ("fish-cakes", "炸魚片|炸魚餅"), ("masago", "多春魚籽|蟹籽"), ("rice", "糯米"), ("sauces", "蒜蓉辣椒|特辣|生抽")],
 "western": [("cod", "鱈魚柳|大西洋|銀鱈"), ("pollock-halibut", "黑線鱈|大比目|青鱈"), ("sole", "龍脷"), ("salmon", ANY), ("sea-bass", ANY),
   ("tilapia", "柳"), ("basa", "柳"), ("lobster", ANY), ("crab", "帝王|雪蟹"), ("scallops", "煙肉卷|芝士|帶子|海扇貝|扇貝"),
   ("white-shrimp", "^白蝦"), ("black-tiger", "帶殼"), ("breaded", "蝴蝶炸蝦|魷魚"), ("squid", "魷魚圈"), ("clams", "青口|釀蜆|蜆"),
   ("crawfish", "小龍蝦|雪蟹肉|蟹肉"), ("tuna", "扒|柳"), ("mackerel", "熱燻"), ("sauces", "雞尾酒醬"), ("dry-goods", "撻皮|酥皮|杏仁")],
 "indian": [("paratha", ANY), ("skewers", "Tandoori|咖喱|沙嗲"), ("tilapia", ANY), ("basa", ANY), ("white-shrimp", "蝦仁"),
   ("black-tiger", "蝦仁"), ("mackerel", "印度鯖魚|馬鮫"), ("squid", "印度魷魚|魷魚圈"), ("other-fish-1", "鯧"), ("rice", "香米"),
   ("sauces", "椰漿")],
}
def text(p): return " ".join(p.get(k, "") for k in ("name_zh_hant", "name_en", "description", "keywords"))
def tags(p):
    if (p.get("audience") or "both") not in ("restaurant", "both"): return ""
    out = []
    for cid, rules in RULES.items():
        for cat, rx in rules:
            if p["category"] == cat and (rx is None or re.search(rx, text(p), re.I)): out.append(cid); break
    return ";".join(out)
def apply(rows, recompute=False):
    n = 0
    for p in rows:
        if recompute or not p.get("cuisines"):
            v = tags(p)
            if v != p.get("cuisines", ""): p["cuisines"] = v; n += 1
    return n
if __name__ == "__main__":
    path = f"{ROOT}/data/products.csv"
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f); rows = list(r); fields = list(r.fieldnames)
    if "cuisines" not in fields: fields.insert(fields.index("audience") + 1, "cuisines")
    n = apply(rows, "--all" in sys.argv)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n"); w.writeheader()
        for p in rows: w.writerow({k: p.get(k, "") for k in fields})
    from collections import Counter
    c = Counter(t for p in rows if p.get("active", "").upper() != "N" for t in (p.get("cuisines") or "").split(";") if t)
    print(f"updated {n} rows;", dict(c))
