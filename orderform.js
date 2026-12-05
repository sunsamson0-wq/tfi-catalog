/* TFI order form: drawn on canvas pages (so Chinese / Vietnamese render) and saved as a Letter-landscape PDF.
   Shared by index.html (customer order list, prices blank) and admin.html (quote with prices). Needs vendor/jspdf. */
window.TFIForm = (function(){
const CO = {
  company: "TFI FOODS LTD.",
  companyZh: "大豐國際",
  address: "Bay 6 - 8, 801 - 30th Street N.E., Calgary, Alberta, Canada T2A 5L7",
  phone: "Tel: (403) 235-2888    Fax: (403) 235-2636",
  web: "Web: www.tfifoods.com",
  rowsPerPage: 12
};
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const money = v => (+v).toFixed(2);
const logos = {};
function loadLogo(src){
  if (!src) return Promise.resolve(null);
  if (!logos[src]) logos[src] = new Promise(res => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = src; });
  return logos[src];
}
function drawPage(rows, info, pageNo, pageCount, opt){
  opt = opt || {};
  const W = 2200, H = 1700, k = W / 11; // 200 dpi; k = px per inch
  const cv = document.createElement("canvas"); cv.width = W; cv.height = H;
  const g = cv.getContext("2d");
  const FONT = '"Helvetica Neue",Arial,"Noto Sans TC","PingFang TC","Microsoft JhengHei","Noto Sans SC","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR","Noto Sans Gurmukhi","Raavi",sans-serif';
  g.fillStyle = "#fff"; g.fillRect(0, 0, W, H);
  g.fillStyle = "#222"; g.strokeStyle = "#333"; g.textBaseline = "alphabetic";
  const font = (px, w) => g.font = `${w || 400} ${px}px ${FONT}`;
  const fit = (s, x, y, maxW, px, w, align) => { s = String(s || ""); let size = px; font(size, w); while (g.measureText(s).width > maxW && size > px * 0.55){ size -= 1; font(size, w); }
    if (g.measureText(s).width > maxW){ while (s.length > 1 && g.measureText(s + "…").width > maxW) s = s.slice(0, -1); s += "…"; }
    g.textAlign = align || "left"; g.fillText(s, x, y); g.textAlign = "left"; };
  const line = (x1, y1, x2, y2, w) => { g.lineWidth = w || 2; g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke(); };
  const M = 0.45 * k, L = M - 0.1 * k, R = W - M + 0.1 * k;   // L..R = table edges; header aligns to them
  // header
  font(62, 800); g.textAlign = "center"; g.fillText("ORDER FORM", W / 2 - 40, 0.75 * k + 4); g.textAlign = "left";
  // company logo (image) with address beside it; falls back to text if the image is missing
  const logo = opt.logo && opt.logo.complete && opt.logo.naturalWidth ? opt.logo : null;
  let cx = M;
  if (logo){
    const lh = 90, lw = Math.round(logo.naturalWidth * lh / logo.naturalHeight), ly = 0.9 * k;
    g.imageSmoothingEnabled = true; g.imageSmoothingQuality = "high";
    g.drawImage(logo, L, ly, lw, lh);
    cx = L + lw + 34;
    font(24); g.fillStyle = "#333"; g.fillText(CO.address, cx, ly + 24); g.fillText(CO.phone, cx, ly + 56); g.fillText(CO.web, cx, ly + 88); g.fillStyle = "#222";
  } else {
    font(44, 700); g.fillText(CO.company + "  " + CO.companyZh, L, 1.2 * k);
    font(24); g.fillText(CO.address, L, 1.2 * k + 40); g.fillText(CO.phone, L, 1.2 * k + 72); g.fillText(CO.web, L, 1.2 * k + 104);
  }
  // ---- header grid: everything aligns to the table's outer edges L..R ----
  const label = (txt, x, y) => { font(30, 600); g.fillText(txt, x, y); };
  const under = (x1, x2, y) => line(x1, y + 8, x2, y + 8, 2);
  // order no / date (right block): labels share one x, underlines share one start
  const RX = R - 4.0 * k, FX = RX + 1.45 * k, yA = 0.75 * k, yB = 1.25 * k;
  label("ORDER No.", RX, yA); under(FX, R, yA); fit(info.orderNo, FX + 10, yA - 4, R - FX - 20, 30, 600);
  label("DATE :", RX, yB); under(FX, R, yB); fit(info.date || today(), FX + 10, yB - 4, R - FX - 20, 30, 600);
  // customer rows: three columns, two rows
  const y1 = 2.05 * k, y2 = 2.5 * k;
  const F1 = L + 1.85 * k, E1 = L + 4.9 * k;                 // column 1 field
  const C2 = L + 5.15 * k, F2 = C2 + 1.05 * k, E2 = F2 + 1.5 * k; // column 2
  const C3 = L + 7.95 * k, F3 = C3 + 0.95 * k;                 // column 3 (ends at R)
  const box = (x1, x2, y) => { g.lineWidth = 3; g.strokeRect(x1, y - 50, x2 - x1, 70); };
  label("CUSTOMER:", L, y1); under(F1, E1, y1); fit(info.customer, F1 + 10, y1 - 4, E1 - F1 - 20, 30, 600);
  label("SHIP TO:", L, y2);  under(F1, E1, y2); fit(info.shipTo, F1 + 10, y2 - 4, E1 - F1 - 20, 28, 500);
  label("A/C No.", C2, y1);  box(F2, E2, y1);   fit(info.acno, F2 + 12, y1 - 4, E2 - F2 - 24, 30, 600);
  label("CARRIER:", C2, y2); under(F2, E2, y2); fit(info.carrier, F2 + 10, y2 - 4, E2 - F2 - 20, 28, 500);
  label("P.O. No.", C3, y1); box(F3, R, y1);    fit(info.pono, F3 + 12, y1 - 4, R - F3 - 24, 30, 600);
  const cb = (x, y, txt, on) => { g.lineWidth = 2; g.strokeRect(x, y - 24, 26, 26); if (on){ font(28, 800); g.fillText("✓", x + 2, y); } font(26); g.fillText(txt, x + 38, y); };
  cb(C3, y2, "Collect", info.freight === "collect"); cb(C3 + 1.25 * k, y2, "Prepaid", info.freight === "prepaid");
  // table
  const top = 2.75 * k, headH = 0.5 * k, rowH = 0.35 * k, n = CO.rowsPerPage, bottom = top + headH + rowH * n;
  const cols = [1.25, 0.8, 1.3, 3.55, 1.05, 1.05, 1.0, 1.1]; const tot = cols.reduce((a, b) => a + b, 0); const unit = (R - L) / tot;
  const xs = [L]; cols.forEach(c => xs.push(xs[xs.length - 1] + c * unit));
  g.lineWidth = 3; line(L, top, R, top, 3); line(L, top + headH, R, top + headH, 3); line(L, bottom, R, bottom, 3);
  xs.forEach((x, i) => line(x, top, x, bottom, (i === 0 || i === xs.length - 1) ? 3 : 2));
  for (let i = 1; i < n; i++) line(L, top + headH + rowH * i, R, top + headH + rowH * i, 1.5);
  const heads = [["PRODUCT", "NUMBER"], ["QTY."], ["BRAND"], ["PRODUCT DESCRIPTION"], ["PACK"], ["SELL PRICE", "$ / lb (X)"], ["UNIT", "$ / (CS)"], ["OFFICE USE"]];
  heads.forEach((h, i) => { const mx = (xs[i] + xs[i + 1]) / 2; font(22, 700); g.textAlign = "center";
    if (h.length === 1) g.fillText(h[0], mx, top + headH / 2 + 8); else { g.fillText(h[0], mx, top + headH / 2 - 6); g.fillText(h[1], mx, top + headH / 2 + 22); } g.textAlign = "left"; });
  rows.forEach((r, i) => {
    const y = top + headH + rowH * i, base = y + rowH / 2 + 10, pad = 10;
    fit(r.sku, xs[0] + pad, base, xs[1] - xs[0] - pad * 2, 28, 700);
    fit(String(r.qty), (xs[1] + xs[2]) / 2, base, xs[2] - xs[1] - pad * 2, 30, 800, "center");
    fit(r.brand, xs[2] + pad, base, xs[3] - xs[2] - pad * 2, 22, 500);
    const w = xs[4] - xs[3] - pad * 2;
    if (r.local){ fit(r.desc, xs[3] + pad, y + rowH * 0.42, w, 22, 600); g.fillStyle = "#555"; fit(r.local, xs[3] + pad, y + rowH * 0.85, w, 20, 400); g.fillStyle = "#222"; }
    else fit(r.desc, xs[3] + pad, base, w, 22, 600);
    fit(r.pack, xs[4] + pad, base, xs[5] - xs[4] - pad * 2, 22, 500);
    // prices (admin quote): per-weight price in SELL PRICE, per-case/piece in UNIT, line amount in OFFICE USE
    if (opt.prices){
      const u = String(r.unit || "CS").toUpperCase(), has = r.price !== "" && r.price != null && !isNaN(r.price);
      if (has) fit(`$${money(r.price)}/${u}`, (/^(LB|KG)$/.test(u) ? (xs[5] + xs[6]) : (xs[6] + xs[7])) / 2, base, xs[6] - xs[5] - pad * 2, 24, 600, "center");
      if (r.amount !== "" && r.amount != null && !isNaN(r.amount)) fit(`$${money(r.amount)}`, xs[8] - pad, base, xs[8] - xs[7] - pad * 2, 26, 700, "right");
    }
  });
  let specR = R;
  if (opt.prices && opt.total != null){        // total under the price columns, last page only
    const ty = bottom + 0.36 * k; specR = xs[5] - 20;
    font(28, 700); g.fillText("TOTAL", xs[5] + 10, ty); fit(`$${money(opt.total)}`, R - 10, ty, xs[8] - xs[6] - 20, 32, 800, "right");
    line(xs[6] + 20, ty + 12, R, ty + 12, 2); line(xs[6] + 20, ty + 18, R, ty + 18, 2);
  }
  // special instructions (up to 3 lines, to the right of / below the label)
  font(28, 600); const sy0 = bottom + 0.36 * k; g.fillText("SPECIAL  INSTRUCTIONS", L, sy0);
  font(26, 500); const lx = L + g.measureText("SPECIAL  INSTRUCTIONS").width + 60; let sy = sy0, x0 = lx, lines = 0;
  for (const s of [[info.contact && "Contact: " + info.contact, info.phone && "Tel: " + info.phone, info.delivery && "Delivery: " + info.delivery].filter(Boolean).join("   "), ...(info.special || "").split(/\n/)]){ let rest = s.trim();
    while (rest && lines < 3){ const maxW = specR - x0 - 10; let cut = rest.length; while (g.measureText(rest.slice(0, cut)).width > maxW && cut > 1) cut--;
      g.fillText(rest.slice(0, cut), x0, sy); rest = rest.slice(cut).trimStart(); sy += 36; x0 = lx; lines++; } }
  font(20); g.fillStyle = "#777"; g.textAlign = "right"; g.fillText(`Page ${pageNo} / ${pageCount}   ·   Lines: ${rows.length}`, R, H - 0.18 * k); g.textAlign = "left";
  return cv;
}

/* rows: [{sku, qty, brand, desc, local, pack, price?, unit?, amount?}]; info: {orderNo, date, customer, shipTo, acno, pono, carrier,
   contact, phone, delivery, special}; opt: {logoSrc, prices, total, fileTag} → {blob, name, canvases} */
async function build(rows, info, opt){
  opt = opt || {};
  const logo = await loadLogo(opt.logoSrc);
  const per = CO.rowsPerPage, pages = Math.max(1, Math.ceil(rows.length / per)), canvases = [];
  for (let i = 0; i < pages; i++) canvases.push(drawPage(rows.slice(i * per, i * per + per), info, i + 1, pages,
    { logo, prices: opt.prices, total: i === pages - 1 ? opt.total : null }));
  const { jsPDF } = window.jspdf;
  const doc = new jsPDF({ orientation: "landscape", unit: "in", format: "letter", compress: true });
  canvases.forEach((cv, i) => { if (i) doc.addPage("letter", "landscape"); doc.addImage(cv.toDataURL("image/jpeg", 0.9), "JPEG", 0, 0, 11, 8.5); });
  const safe = (info.customer || "Order").replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "").slice(0, 40) || "Order";
  const name = `TFI-${opt.fileTag || "Order"}-${info.orderNo ? info.orderNo + "-" : ""}${safe}-${(info.date || today()).replace(/-/g, "")}.pdf`;
  return { blob: doc.output("blob"), name, canvases };
}
return { CO, build, today };
})();
