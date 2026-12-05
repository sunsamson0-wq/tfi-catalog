# TFI Foods online product catalog

Static website (GitHub Pages) for TFI Foods' Calgary customers (restaurant / grocery owners) to browse
products, build an order list and send it (WhatsApp / SMS / WeChat) or share an order-form PDF from their phone.
Orders are numbered and logged to a Google Sheet through a Google Apps Script web app (`tools/google-apps-script/Code.gs`).

- Live site: https://sunsamson0-wq.github.io/tfi-catalog/
- Admin page (owner only, GitHub token login): https://sunsamson0-wq.github.io/tfi-catalog/admin.html
- Pushing to `main` redeploys the site in ~1–2 minutes. The owner talks to Claude in Traditional Chinese.

## Files
- `index.html` — the whole customer site (vanilla JS, no build step). Company info for the order form is in `CONFIG` at the top.
- `admin.html` — database editor; commits `data/products.csv` and photos straight to GitHub via the API (one commit per publish).
- `data/products.csv` — **the database** (UTF-8 with BOM, CRLF). One row per SKU.
- `data/descriptions.csv` — shared product descriptions (key, zh_hant, zh_hans, en, vi, ko, pa, es). Products point to one via `about_key`;
  the same product in other sizes/packs/grades shares the key (`tools/about_keys.py`). Shown in the product detail view.
- `data/settings.json` — `showDescriptions` switch (shows/hides all descriptions) plus order settings `orderApi`, `whatsapp`, `wechatId`.
- `tools/google-apps-script/Code.gs` — order backend pasted into the Google Sheet's Apps Script (actions create / ping / list / get / update).
- `data/cuisines.csv` — restaurant types for 「👨‍🍳 餐廳食材推薦」 (id, order, icon, names and a one-line description in every language).
  `tools/tag_cuisines.py` holds the rules (category + name regex) that suggested each product's `cuisines`; `tools/update.py`
  applies them to new rows. The owner adjusts them per product with checkboxes in admin.html.
- `data/categories.csv`, `data/groups.csv` — categories and departments, names in every language + search keywords; categories also carry a selling-point description (`desc_*`).
- `img/catalog/` — photos cut from the 2023–2024 PDF catalog; `img/products/<SKU>.jpg` — photos added later.
- `vendor/jspdf.umd.min.js` — PDF generation (order form is drawn on a canvas so CJK/Vietnamese render).
- `orderform.js` — the order form drawing + PDF (`TFIForm.build`), shared by both pages; company address/phone live here.
  The admin order editor's 「📄 Order Form PDF」 fills SELL PRICE ($/LB or KG), UNIT ($/CS or PC), the line amount (OFFICE USE) and a TOTAL.
- `tools/update.py` — links `img/products/<SKU>.*` photos and fills missing names via the Claude API; also builds `dist/` (git-ignored single-file version).
- `.github/workflows/translate.yml` — runs `tools/update.py` on pushes that touch the CSV (needs repo secret `ANTHROPIC_API_KEY`).
- `tools/extract_pdf.py`, `tools/make_initial_csv.py` — one-off scripts used to build the first CSV from the PDF.

## products.csv columns
`sku, category, also_in (;-separated category ids), brand, description (original catalog code, printed on the order form),
pack, size, sell_unit (KG/LB/PC/CS), name_en, name_zh_hant, name_zh_hans, name_vi, name_ko, name_pa, name_es, keywords (alt names, any language),
image, active (N = hidden), is_new (Y), featured (Y), promo (Y = home-page 特價推薦), audience (retail / restaurant / both),
cuisines (;-separated restaurant-type ids from data/cuisines.csv), catalog_page`

## Product decisions (keep these)
- Languages (7): English, 繁體, 简体, Tiếng Việt, 한국어 (ko), ਪੰਜਾਬੀ (pa, Gurmukhi), Español (es, Latin American). Chosen from
  Calgary's 2021 census home languages. Missing text falls back to English (Chinese falls back to 繁體). Korean search results use
  Korean word order. Category, group and cuisine files carry name_*/desc_* for every language.
- Every card shows the localized name, the English name, the yellow SKU tag and the catalog code, in every language.
- Home page has two entries: **⭐ Calgary 精選** (`featured=Y`, well stocked, 122 SKUs from the Calgary price list)
  and **📦 所有產品** (may need transfer). Non-featured cards show an orange 「可能需調貨」 tag; featured sort first.
- Home page shows 「🔥 特價推薦」 (`promo=Y`) under the two entries; cards get an orange 「特價」 tag. No prices are shown.
- Customer type: home page asks 「您是哪類客戶？」 (🏪 超市／零售 / 🍽️ 餐廳 / 👀 全部); the choice is remembered and filters every
  view by `audience` (`both` shows for everyone). An exact SKU search still finds any product. `tools/classify_audience.py`
  suggests the value from category and pack size; `tools/update.py` fills it for new rows.
- 「👨‍🍳 餐廳食材推薦」: home-page entry (hidden when the customer chose 超市) → `#rec` list of 10 restaurant types → `#r-<id>`
  page with the type's description, department chips and one section per category (featured first, 6 shown, 「顯示全部」 expands).
  These pages ignore the audience filter (tags are only on restaurant/both items).
- Product lists have a 「顯示方式 ▦ 圖卡 / ☰ 列表」 switch above the first list (not on home or cart), remembered in
  localStorage `tfi.view`; list mode (`html.vlist`) shows one compact row per product but keeps name, English name, SKU and code.
- Discontinued items are hidden with `active=N`, not deleted.
- Fish with several Chinese names: main name first, alternative in brackets, e.g. 羅非魚（鯽魚）; other names go in `keywords`.
- Peeled & deveined shrimp (P/D, CPD) are named 蝦仁 (e.g. 白蝦仁 單凍), not 去殼去腸; 去殼去腸 stays only as a search keyword.
- Simplified Chinese uses Mainland terms (巧克力, 草莓, 金枪鱼, 酱油); Traditional uses HK/Canadian grocer terms.
- Prices are never put in the CSV — the repo is public.
- Ordering: the cart asks only for store name, address, contact person and phone (all required). 「📤 發送訂單」 opens a
  chooser: 🟢 WhatsApp (`wa.me/<settings.whatsapp>`, opened from a big green button tap so the page stays), 💬 SMS to
  `CONFIG.orderSms` (iOS `sms:NUM&body=`, Android `?body=`), 💚 WeChat (only when `settings.wechatId` is set: WeChat cannot
  prefill, so the customer copies the order and sends it to that ID). The customer always taps Send themselves.
- Order numbers: before opening the app the site POSTs the order to `settings.orderApi` (Apps Script `/exec` URL, text/plain,
  no key) which appends a row to the "Orders" sheet and returns `TFIyyMMdd-NNN` (daily sequence). If that fails or is not set,
  a local number `TFIyyMMdd-Whhmmss` is used so ordering never breaks. The number is shown big and put at the top of the message.
- Admin 「📋 訂單」 tab: list/search orders, edit status, A/C No., P.O., carrier, delivery date, office notes, lines with
  price/unit/amount; saves back to the sheet (`update`). Admin actions need the ADMIN_KEY set in the script's Script Properties.
  「WhatsApp 報價給客戶」 / 「複製報價」 write the quote in the language the customer ordered in (sheet column `lang`; product names
  from products.csv, units localized; falls back to 繁體) and send it to the customer's phone. Prices live only in the private Google Sheet.
  「⚙️ 訂單設定」 edits orderApi / whatsapp / wechatId in `data/settings.json` (published with the next 發佈).
- Cart page opens with a large notice: 「先詢價，後下單 — 選好想要的貨品並發送給我們，我們會以電話或訊息為您提供最新報價，經您確認後才會正式下單。」
- Order form PDF mirrors TFI's paper form (Letter landscape, 12 rows/page): Product No, Qty, Brand, Description, Pack, price columns left blank, Office Use.

## Checking changes
Open `index.html` through a local server (`python3 -m http.server`, then http://localhost:8000) — the site fetches the CSVs,
so opening the file directly shows a load error. `python3 tools/build_standalone.py` builds `dist/tfi-catalog-standalone.html`
that works without a server.
