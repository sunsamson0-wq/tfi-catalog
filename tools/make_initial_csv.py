"""One-off: turn _extracted.json + translations into data/products.csv (the editable database)."""
import json, csv, re, os, sys
import opencc
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SP = sys.argv[1]  # folder with uniq.txt / t1-3.txt
rows = json.load(open(f"{ROOT}/tools/_extracted.json"))
uniq = open(f"{SP}/uniq.txt").read().split("\n")
tr = {}
for f in ("t1.txt", "t2.txt", "t3.txt"):
    for line in open(f"{SP}/{f}"):
        i, en, zh, vi = line.rstrip("\n").split("|")
        tr[uniq[int(i) - 1]] = (en, zh, vi)
t2s = opencc.OpenCC("t2s")
FIX = [("朱古力", "巧克力"), ("士多啤梨", "草莓"), ("云呢拿", "香草"), ("劏净", "处理干净"), ("未劏", "未处理"), ("㓥净", "处理干净"), ("未㓥", "未处理"),
       ("吞拿鱼", "金枪鱼"), ("忌廉", "奶油"), ("豉油", "酱油"), ("粟米", "玉米"), ("布甸", "布丁"), ("安士", "盎司"),
       ("公仔面", "方便面"), ("雪条", "冰棍"), ("雪葩", "冰沙"), ("雪糕", "冰淇淋"), ("提子", "葡萄"), ("芥辣", "芥末"),
       ("沙律", "沙拉"), ("咖喱", "咖喱"), ("厘米", "厘米"), ("煙肉", "培根"), ("烟肉", "培根"), ("沙甸鱼", "沙丁鱼"),
       ("番茄汁", "番茄酱"), ("单冻", "单冻")]
def to_hans(s):
    s = t2s.convert(s)
    for a, b in FIX: s = s.replace(a, b)
    return s

PAGE = {5:"black-tiger",6:"black-tiger",7:"white-shrimp",8:"white-shrimp",9:"nobashi",10:"argentine-shrimp",
 11:"ecuador-shrimp",12:"white-shrimp",13:"white-shrimp",14:"white-shrimp",16:"cod",17:"sole",18:"basa",
 19:"pollock-halibut",20:"sea-bass",21:"salmon",22:"mackerel",23:"tilapia",24:"eel-ling",25:"other-fish-1",
 26:"other-fish-2",28:"tuna",30:"squid-tentacles",31:"squid",32:"cuttlefish",33:"octopus",34:"clams",35:"crab",
 36:"crawfish",37:"lobster",38:"scallops",39:"masago",40:"breaded",42:"meal-kits",43:"meal-kits",45:"dumplings",
 46:"dumplings",47:"skewers",48:"fish-balls",49:"spring-rolls",50:"fish-cakes",51:"frog-legs",52:"paratha",
 53:"pancakes",54:"abalone",55:"herring",56:"sushi-supplies",58:"noodles",60:"rice",61:"rice",62:"confectionery",
 63:"confectionery",64:"ice-bars",65:"ice-bars",66:"drinks",67:"seafood-snacks",68:"sauces"}
def cat_of(r):
    p, d = r["page"], r["desc"]
    if p == 57:
        return "noodles" if d.startswith("Noodle") else "spring-rolls" if d.startswith("Spring") else "dumplings"
    if p in (62, 63):
        if d.startswith("Ice-Bar"): return "ice-bars"
        if d.startswith("Drink"): return "drinks"
    return PAGE[p]

def unit_size(r):
    size = r["size"]
    unit = r["unit"]
    return size, unit

prods = {}
order = []
for r in rows:
    sku = r["sku"]
    c = cat_of(r)
    if sku in prods:
        p = prods[sku]
        if c != p["category"] and c not in p["also_in"]: p["also_in"].append(c)
        if not p["image"] and r["img"]: p["image"] = r["img"]
        continue
    en, zh, vi = tr[r["desc"]]
    prods[sku] = dict(sku=sku, category=c, also_in=[], brand=r["brand"], description=r["desc"],
                      pack=r["pack"], size=r["size"], sell_unit=r["unit"],
                      name_en=en, name_zh_hant=zh, name_zh_hans=to_hans(zh), name_vi=vi,
                      keywords="", image=(f"img/catalog/{r['img']}" if r["img"] else ""), active="Y", is_new="",
                      catalog_page=r["page"])
    order.append(sku)
for sku in ("V5241", "V5242", "V5243"): prods[sku]["is_new"] = "Y"   # 'New Arrival' ramen kits (catalog p.2)
for p in prods.values():
    if p["image"] and not p["image"].startswith("img/"): p["image"] = "img/catalog/" + p["image"]

cols = ["sku","category","also_in","brand","description","pack","size","sell_unit","name_en","name_zh_hant",
        "name_zh_hans","name_vi","keywords","image","active","is_new","catalog_page"]
with open(f"{ROOT}/data/products.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
    for sku in order:
        p = dict(prods[sku]); p["also_in"] = ";".join(p["also_in"]); w.writerow(p)
print(len(order), "products")
