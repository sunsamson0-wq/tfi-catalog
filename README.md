# TFI Foods 產品目錄 App

客戶用手機瀏覽產品 → 加入訂貨單 → 以 WhatsApp／短信／微信發送（自動編單號、記錄到 Google 表格），或生成 Order Form PDF 分享。
支援 English／繁體中文／简体中文／Tiếng Việt，任何語言下都會顯示 **黃色產品編號** 及 **目錄原始英文代碼**。

## 檔案結構
```
index.html                 App 本體（公司地址、電話等在檔案頂部的 CONFIG 修改）
data/products.csv          ★ 產品資料庫（962 個 SKU）——平時只需改這個
data/categories.csv        類別（名稱四語、搜尋別名 keywords）
data/groups.csv            部門（蝦、魚類…）
img/catalog/               從 PDF 目錄抽出的產品照片
img/products/              ★ 你之後新增的產品照片放這裡（用 SKU 命名）
tools/update.py            更新工具：自動配對照片 + AI 翻譯新產品 + 重建單檔版
dist/tfi-catalog-standalone.html   單一檔案版（資料、圖片全包在內，可直接打開預覽）
```

## 管理介面（推薦）
網址：**https://sunsamson0-wq.github.io/tfi-catalog/admin.html**（手機或電腦都可以用）

- 第一次使用要貼上 GitHub 存取金鑰（頁面上有步驟），只需做一次。
- 可以搜尋、修改、新增、下架或刪除產品，也可以直接拍照或上傳相片。
- 改好後按「🚀 發佈到網站」，網站約 1–2 分鐘後更新。
- 四語品名留空 → GitHub 會自動請 Claude 翻譯（需要在 repo 設定 `ANTHROPIC_API_KEY`，見下面）。

### 設定 AI 自動翻譯（只需一次）
1. 到 https://console.anthropic.com/settings/keys 建立一個 API key。
2. 打開 repo 的 Settings → Secrets and variables → Actions → New repository secret。
3. Name 填 `ANTHROPIC_API_KEY`，Secret 貼上 key，按 Add secret。
之後每次資料庫有新產品，`.github/workflows/translate.yml` 會自動翻譯並更新網站。

## products.csv 欄位
| 欄位 | 說明 |
|---|---|
| sku | 產品編號（唯一） |
| category | 主類別 id（見 categories.csv） |
| also_in | 同時出現在其他類別，用 `;` 分隔，例如 `skewers;breaded` |
| brand / description / pack / size | 品牌、目錄原始代碼、包裝、規格（訂貨單會印出） |
| sell_unit | 計價單位（如 KG、CS），可留空 |
| name_en / name_zh_hant / name_zh_hans / name_vi | 四語品名（留空 → AI 自動翻譯） |
| keywords | 搜尋別名，任何語言，逗號分隔（例如 `鯽魚,吳郭魚,cá rô phi`） |
| image | 圖片路徑或網址，留空則顯示類別圖示 |
| active | `N` = 暫時下架（不顯示），其他 = 顯示 |
| is_new | `Y` = 標示「新品」並顯示在首頁 |
| featured | `Y` = 標示「⭐ 精選」（Calgary 現貨充足），首頁有專區，類別內排在最前 |

用 Excel 編輯時，請存成 **「CSV UTF-8（逗號分隔）」**，否則中文／越南文會亂碼。

## 新增產品
1. 在 products.csv 加一行，至少填 `sku, category, brand, description, pack, size`（四語品名可留空）。
2. 執行：
   ```bash
   pip install anthropic
   ant auth login          # 或設定 ANTHROPIC_API_KEY
   python3 tools/update.py
   ```
   工具只會翻譯「品名有空格」的產品，已翻譯好的不會被改動。
   想重新翻譯某些產品：`python3 tools/update.py --redo 140060,296838`
   （AI 翻譯使用 Claude；若請求被安全機制拒絕會自動改由備用模型處理。）

## 新增／更換產品照片
把照片用 SKU 命名放進 `img/products/`，例如 `img/products/140060.jpg`，然後執行
`python3 tools/update.py --no-ai`，照片會自動填入 image 欄位。也可以直接在 image 欄位填圖片網址。

## 上線
App 需要放在網頁伺服器上（會讀取 data/*.csv），例如 GitHub Pages、Netlify、公司網站的一個資料夾。
上傳整個資料夾即可；之後更新只需重新上傳 `data/products.csv` 及新照片。

## 訂單記錄（Google 表格）設定
1. 開一個新的 Google 表格（sheets.new），選單「擴充功能 → Apps Script」。
2. 把 `tools/google-apps-script/Code.gs` 全部內容貼上，儲存。
3. 左邊「專案設定 ⚙️ → 指令碼屬性」新增 `ADMIN_KEY`，值是你自訂的訂單管理密碼。
4. 右上「部署 → 新增部署作業 → 網頁應用程式」：執行身分「我」，存取權「所有人」→ 部署，授權後複製 `/exec` 網址。
5. 後台 admin.html →「📋 訂單」→「⚙️ 訂單設定」貼上網址（微信號也在這裏填）→ 發佈。

之後每張訂單自動編號（例如 `TFI241204-001`）寫進表格「Orders」分頁；在後台「📋 訂單」可搜尋、填價錢、客戶編號、送貨日期等，
再按「WhatsApp 報價給客戶」。改了 Code.gs 要「部署 → 管理部署作業 → 編輯 → 新版本」才會生效。
