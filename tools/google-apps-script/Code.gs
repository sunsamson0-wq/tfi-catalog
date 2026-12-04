/**
 * TFI Foods catalog — order inbox (Google Apps Script web app).
 * Paste this whole file into Extensions → Apps Script of your Google Sheet, then
 *   1) Project Settings → Script Properties → add ADMIN_KEY = (your own order-admin password)
 *   2) Deploy → New deployment → Web app → Execute as: Me, Who has access: Anyone → Deploy
 *   3) Copy the Web app URL (…/exec) into the admin page → ⚙️ 訂單設定.
 * Customers can only CREATE orders. Listing / reading / editing orders needs ADMIN_KEY.
 */
var SHEET = 'Orders';
var TZ = 'America/Edmonton';
var HEAD = ['order_no', 'created_at', 'status', 'channel', 'lang', 'store', 'address', 'contact', 'phone', 'customer_notes',
            'items_text', 'total_lines', 'total_qty', 'total_amount', 'ac_no', 'po_no', 'carrier', 'delivery_date',
            'office_notes', 'updated_at', 'lines_json'];
var EDITABLE = ['status', 'store', 'address', 'contact', 'phone', 'customer_notes', 'ac_no', 'po_no', 'carrier', 'delivery_date', 'office_notes'];

function doGet() { return out_({ ok: true, service: 'tfi-orders' }); }

function doPost(e) {
  var req;
  try { req = JSON.parse(e.postData.contents); } catch (x) { return out_({ ok: false, error: 'bad request' }); }
  try {
    if (req.action === 'create') return out_(create_(req.order || {}));
    var key = PropertiesService.getScriptProperties().getProperty('ADMIN_KEY');
    if (!key || req.key !== key) return out_({ ok: false, error: 'unauthorized' });
    if (req.action === 'ping') return out_({ ok: true });
    if (req.action === 'list') return out_(list_(req));
    if (req.action === 'get') return out_(getOne_(req.orderNo));
    if (req.action === 'update') return out_(update_(req.orderNo, req.fields || {}));
    return out_({ ok: false, error: 'unknown action' });
  } catch (err) { return out_({ ok: false, error: String(err) }); }
}

function out_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
function clip_(v, n) { return String(v == null ? '' : v).slice(0, n || 500); }
function now_() { return Utilities.formatDate(new Date(), TZ, 'yyyy-MM-dd HH:mm'); }

function sheet_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(SHEET);
  if (!sh) sh = ss.insertSheet(SHEET);
  if (sh.getLastRow() === 0) {
    sh.getRange(1, 1, 1, HEAD.length).setValues([HEAD]).setFontWeight('bold');
    sh.setFrozenRows(1);
    sh.getRange(1, 1, sh.getMaxRows(), HEAD.length).setNumberFormat('@');   // keep phone numbers / codes as text
  }
  return sh;
}

function cleanLines_(lines) {
  return (Array.isArray(lines) ? lines : []).slice(0, 300).map(function (l) {
    var qty = Number(l.qty) || 0, price = l.price === '' || l.price == null ? '' : Number(l.price);
    var amount = l.amount === '' || l.amount == null ? '' : Number(l.amount);
    if (isNaN(price)) price = ''; if (isNaN(amount)) amount = '';
    return { sku: clip_(l.sku, 40), qty: qty, name: clip_(l.name, 200), brand: clip_(l.brand, 80), desc: clip_(l.desc, 200),
             pack: clip_(l.pack, 60), size: clip_(l.size, 60), price: price, unit: clip_(l.unit, 10), amount: amount };
  }).filter(function (l) { return l.sku && l.qty > 0; });
}
function totals_(lines) {
  var qty = 0, amount = 0, priced = false;
  lines.forEach(function (l) { qty += l.qty; if (l.amount !== '') { amount += l.amount; priced = true; } });
  var text = lines.map(function (l) {
    return l.sku + ' x' + l.qty + (l.price !== '' ? ' @ $' + l.price + (l.unit ? '/' + l.unit : '') : '') + (l.amount !== '' ? ' = $' + l.amount.toFixed(2) : '');
  }).join('\n');
  return { total_lines: lines.length, total_qty: qty, total_amount: priced ? amount.toFixed(2) : '', items_text: text };
}

function create_(o) {
  if (!clip_(o.store).trim() || !clip_(o.phone).trim()) return { ok: false, error: 'missing store or phone' };
  var lines = cleanLines_(o.lines);
  if (!lines.length) return { ok: false, error: 'no items' };
  var lock = LockService.getScriptLock(); lock.waitLock(15000);
  try {
    var day = Utilities.formatDate(new Date(), TZ, 'yyMMdd');
    var props = PropertiesService.getScriptProperties();
    var n = (parseInt(props.getProperty('seq_' + day), 10) || 0) + 1;
    props.setProperty('seq_' + day, String(n));
    var no = 'TFI' + day + '-' + ('00' + n).slice(-3);
    var t = totals_(lines);
    var row = { order_no: no, created_at: now_(), status: '新訂單', channel: clip_(o.channel, 20), lang: clip_(o.lang, 10),
                store: clip_(o.store, 200), address: clip_(o.address, 300), contact: clip_(o.contact, 100), phone: clip_(o.phone, 50),
                customer_notes: clip_(o.notes, 1000), lines_json: JSON.stringify(lines), updated_at: '' };
    for (var k in t) row[k] = t[k];
    sheet_().appendRow(HEAD.map(function (h) { return row[h] == null ? '' : row[h]; }));
    return { ok: true, orderNo: no };
  } finally { lock.releaseLock(); }
}

function rows_() {
  var sh = sheet_(), n = sh.getLastRow();
  if (n < 2) return [];
  var head = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  return sh.getRange(2, 1, n - 1, head.length).getValues().map(function (v, i) {
    var o = { _row: i + 2 }; head.forEach(function (h, j) { o[h] = v[j] instanceof Date ? Utilities.formatDate(v[j], TZ, 'yyyy-MM-dd') : v[j]; }); return o;
  });
}

function list_(req) {
  var q = clip_(req.q, 100).toLowerCase(), st = clip_(req.status, 20), limit = Math.min(Number(req.limit) || 300, 1000);
  var all = rows_().filter(function (o) {
    if (st && o.status !== st) return false;
    if (q && [o.order_no, o.store, o.contact, o.phone, o.ac_no, o.items_text].join(' ').toLowerCase().indexOf(q) < 0) return false;
    return true;
  });
  all.sort(function (a, b) { return String(b.order_no).localeCompare(String(a.order_no)); });
  return { ok: true, total: all.length, orders: all.slice(0, limit).map(function (o) { delete o.lines_json; delete o._row; return o; }) };
}

function getOne_(no) {
  var o = rows_().filter(function (r) { return r.order_no === no; })[0];
  if (!o) return { ok: false, error: 'not found' };
  try { o.lines = JSON.parse(o.lines_json || '[]'); } catch (x) { o.lines = []; }
  delete o.lines_json; delete o._row;
  return { ok: true, order: o };
}

function update_(no, fields) {
  var lock = LockService.getScriptLock(); lock.waitLock(15000);
  try {
    var sh = sheet_(), list = rows_(), o = list.filter(function (r) { return r.order_no === no; })[0];
    if (!o) return { ok: false, error: 'not found' };
    var head = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
    var set = {};
    EDITABLE.forEach(function (k) { if (fields[k] !== undefined) set[k] = clip_(fields[k], k === 'office_notes' || k === 'customer_notes' ? 2000 : 300); });
    if (fields.lines !== undefined) {
      var lines = cleanLines_(fields.lines), t = totals_(lines);
      set.lines_json = JSON.stringify(lines); for (var k in t) set[k] = t[k];
    }
    set.updated_at = now_();
    var rowVals = sh.getRange(o._row, 1, 1, head.length).getValues()[0];
    head.forEach(function (h, j) { if (set[h] !== undefined) rowVals[j] = set[h]; });
    sh.getRange(o._row, 1, 1, head.length).setValues([rowVals]);
    return getOne_(no);
  } finally { lock.releaseLock(); }
}
