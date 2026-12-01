// IP Fraud Check: day picker, tally, table, verdict tagging. All text goes in through textContent.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const h = (tag, attrs = {}, ...kids) => {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) el.append(k instanceof Node ? k : String(k));
  return el;
};
const svg = d => {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 16 16'); s.setAttribute('aria-hidden', 'true');
  s.innerHTML = `<path d="${d}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>`;
  return s;
};
const ICON_UP = 'M4 10l4-4 4 4', ICON_DOWN = 'M4 6l4 4 4-4';

async function api(url, opts = {}) {
  const res = await fetch(url, opts);
  if (res.status === 401) { location.href = '/login?next=' + encodeURIComponent(location.pathname + location.search); throw new Error('signed out'); }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(body.error || `Request failed (${res.status})`), body);
  return body;
}
const postJSON = (url, data) => api(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });

// ---------- state lives in the URL ----------
const DEFAULTS = { day: '', v: 'awaiting', risk: '', q: '', sort: 'risk', dir: 'desc', page: '0', size: '50' };
const state = { ...DEFAULTS, ...Object.fromEntries(new URLSearchParams(location.search)) };
function saveState() {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(state)) if (v !== DEFAULTS[k] && v !== '' ) p.set(k, v);
  history.replaceState(null, '', p.toString() ? '?' + p : location.pathname);
}
function queryParams(extra = {}) {
  const p = new URLSearchParams();
  if (state.day && state.day !== 'all') p.set('check_date', state.day);
  if (state.v === 'listed') p.set('blocked', 'YES');
  else if (state.v) p.set('verdict', state.v);
  if (state.risk) p.set('risk', state.risk);
  if (state.q) p.set('q', state.q);
  for (const [k, v] of Object.entries(extra)) p.set(k, v);
  return p;
}

let batches = [];
let rows = [];
let total = 0;
const selected = new Set();
let focusId = null;
let loadSeq = 0;

// ---------- days and tally ----------
async function loadBatches() {
  batches = await api('/api/batches');
  const sel = $('#day');
  sel.replaceChildren(h('option', { value: 'all' }, 'All days'), ...batches.map(b => h('option', { value: b.check_date }, b.check_date)));
  if (!state.day) state.day = batches[0]?.check_date || 'all';
  if (state.day !== 'all' && !batches.some(b => b.check_date === state.day)) state.day = batches[0]?.check_date || 'all';
  sel.value = state.day;
  renderTally();
  if (!batches.length) toggleDrawer('upload', true);
  return batches.some(b => b.pending > 0);
}

function sumBatches() {
  const list = state.day === 'all' ? batches : batches.filter(b => b.check_date === state.day);
  const s = { total: 0, on_blocklist: 0, pending: 0, errors: 0, awaiting: 0, block: 0, whitelist: 0 };
  for (const b of list) for (const k in s) s[k] += b[k] || 0;
  return s;
}

function renderTally() {
  const s = sumBatches();
  const cell = (v, fig, label, cls = '') => h('button', {
    type: 'button', class: 'tally__cell', 'aria-pressed': String(state.v === v),
    onclick: () => { state.v = v; state.page = '0'; syncControls(); loadRows(); },
  }, h('span', { class: `tally__fig ${cls}` }, fig), h('span', { class: 'tally__label' }, label));
  let lookup;
  if (s.pending) lookup = h('span', { class: 'tally__note' }, 'Looking up now');
  else if (s.errors) lookup = h('span', { class: 'tally__note' }, `${s.errors} failed. `,
    h('button', { type: 'button', class: 'btn btn--text', onclick: retryErrors }, 'Retry'));
  else lookup = h('span', { class: 'tally__note' }, s.total ? 'All looked up' : 'Nothing uploaded');
  $('#tally').replaceChildren(
    cell('awaiting', s.awaiting, 'Awaiting verdict', 'is-lead'),
    cell('whitelist', s.whitelist, 'Whitelisted'),
    cell('listed', s.on_blocklist, 'Already on blocklist'),
    cell('', s.total, 'Unique IP:Port'),
    h('div', { class: 'tally__cell' }, h('span', { class: 'tally__fig' }, s.pending), h('span', { class: 'tally__label' }, 'Lookups queued'), lookup),
  );
}

async function retryErrors() {
  await api('/api/retry?date=' + (state.day === 'all' ? '' : state.day), { method: 'POST' });
  tick();
}

// ---------- table ----------
const colspan = () => $$('#grid thead th:not([hidden])').length;
function skeleton() {
  $('#rows').replaceChildren(...Array.from({ length: 8 }, () =>
    h('tr', { class: 'skeleton', 'aria-hidden': 'true' }, ...Array.from({ length: colspan() }, () => h('td', {}, h('span'))))));
}

async function loadRows({ quiet = false } = {}) {
  saveState();
  updateExports();
  const seq = ++loadSeq;
  if (!quiet) skeleton();
  try {
    const data = await api('/api/rows?' + queryParams({ sort: state.sort, dir: state.dir, page: state.page, size: state.size }));
    if (seq !== loadSeq) return;
    rows = data.rows; total = data.total;
    renderRows();
  } catch (e) {
    if (seq !== loadSeq) return;
    $('#rows').replaceChildren(stateRow('The table did not load', `${e.message}. Check that the container is running, then try again.`,
      h('button', { class: 'btn', type: 'button', onclick: () => loadRows() }, 'Try again')));
  }
}

function stateRow(title, text, action) {
  return h('tr', { class: 'state-row' }, h('td', { colspan: colspan() },
    h('div', { class: 'state' }, h('h2', {}, title), h('p', {}, text), action)));
}

function emptyState() {
  if (!batches.length) return stateRow('No days uploaded yet', 'Upload the test data and the blocklist for today. Each unique IP:Port is checked against the blocklist and the rest are looked up on Scamalytics.',
    h('button', { class: 'btn btn--ink', type: 'button', onclick: () => toggleDrawer('upload', true) }, 'Upload data'));
  if (state.q) return stateRow(`Nothing matches “${state.q}”`, state.day === 'all' ? 'No day has this IP, hostname or ISP.' : 'Try All days to search every day you uploaded.',
    state.day !== 'all' && h('button', { class: 'btn', type: 'button', onclick: () => { state.day = 'all'; syncControls(); refresh(); } }, 'Search all days'));
  if (state.v === 'awaiting') return stateRow('Every IP:Port on this day has a verdict', 'Export the whitelist, or switch to All to review the day.',
    h('a', { class: 'btn', href: $('#export-white').href }, 'Export whitelist'));
  return stateRow('No rows for these filters', 'Change the verdict or risk filter to see more.',
    h('button', { class: 'btn', type: 'button', onclick: () => { state.v = ''; state.risk = ''; syncControls(); loadRows(); } }, 'Show all rows'));
}

const riskClass = r => 'risk risk--' + String(r || '').replace(/\s+/g, '-');

function reasonCell(r) {
  const input = h('input', {
    class: 'input reason-input', type: 'text', value: r.reason || '', maxlength: '300', placeholder: 'Add reason',
    'aria-label': `Reason for ${r.blockedaddr}`, 'data-id': r.id,
  });
  const save = async () => {
    const value = input.value.trim();
    if (value === (r.reason || '')) return;
    try {
      const res = await postJSON('/api/reason', { id: r.id, reason: value });
      r.reason = res.reason || '';
      input.value = r.reason;
      input.removeAttribute('aria-invalid');
      announce(`Reason saved for ${r.blockedaddr}.`);
    } catch (err) {
      input.setAttribute('aria-invalid', 'true');
      announce(`Reason not saved: ${err.message}`, true);
    }
  };
  input.addEventListener('change', save);
  input.addEventListener('click', e => e.stopPropagation());
  input.addEventListener('keydown', async e => {
    if (e.key === 'Enter') { e.preventDefault(); await save(); input.closest('tr').focus(); }
    if (e.key === 'Escape') { input.value = r.reason || ''; input.closest('tr').focus(); }
  });
  return input;
}

function tagCell(r) {
  if (r.blocked === 'YES') return h('span', { class: 'tag tag--listed' }, 'On blocklist');
  if (r.verdict) return h('span', { class: 'tags' },
    h('span', { class: `tag tag--${r.verdict}${r._new ? ' is-new' : ''}` }, h('span', { class: 'tag__ink' }, r.verdict === 'block' ? 'Blocked' : 'Whitelisted')),
    h('button', { class: 'btn btn--text btn--sm', type: 'button', 'aria-label': `Clear verdict for ${r.blockedaddr}`, onclick: e => { e.stopPropagation(); setVerdict([r.id], null); } }, 'Undo'));
  return h('span', { class: 'tags' },
    h('button', { class: 'btn btn--sm', type: 'button', 'aria-label': `Whitelist ${r.blockedaddr}`, onclick: e => { e.stopPropagation(); setVerdict([r.id], 'whitelist'); } }, 'Whitelist'));
}

const dash = v => v ? v : h('span', { class: 'muted' }, '–');
const trunc = (v, cls = 'cell-trunc') => h('td', { class: cls, title: v || '' }, dash(v));
// Lists from Shodan can run long: show the first few, keep the full list in the tooltip.
const list = (v, max = 4) => {
  if (v == null) return dash(null);
  const items = v.split(',').filter(Boolean);
  if (!items.length) return h('span', { class: 'muted' }, 'None');
  return items.length > max ? `${items.slice(0, max).join(', ')}, +${items.length - max} more` : items.join(', ');
};
// "AbuseIPDB: limit reached; OTX: timed out" -> the note for one source, shown in that source's cell.
const errFor = (r, src) => {
  const m = (r.lookup_errors || '').split('; ').find(e => e.startsWith(src + ':'));
  return m && h('small', { class: 'lookup-err' }, `${src} ${m.slice(src.length + 2)}`);
};
function otxCell(r) {
  const err = errFor(r, 'OTX');
  if (r.otx_count == null) return h('td', { class: 'cell-hosts' }, err || dash(null));
  return h('td', { class: 'cell-hosts stack', title: (r.otx_domains || '').replace(/,/g, ', ') },
    h('span', {}, r.otx_count ? r.otx_domains.split(',').slice(0, 3).join(', ') : h('span', { class: 'muted' }, 'None')),
    r.otx_count > 0 && h('small', { class: 'muted' }, `${r.otx_count} domains, last seen ${r.otx_last}`),
    err);
}
// SecurityTrails: does the hostname seen in the traffic resolve to this IP today?
function stCell(r) {
  const err = errFor(r, 'SecurityTrails');
  if (!r.st_host) return h('td', { class: 'stack' }, err || dash(null));
  const ips = r.st_ips ? r.st_ips.replace(/,/g, ', ') : 'no A record';
  return h('td', { class: 'cell-hosts stack', title: `${r.st_host}: ${ips}` },
    h('span', {}, r.st_host),
    r.st_match === 'YES' ? h('small', { class: 'listed-ok' }, 'Points to this IP')
      : h('small', { class: 'muted' }, `Points to ${ips}`),
    err);
}
const abuseRisk = n => n >= 75 ? 'very high' : n >= 40 ? 'high' : n >= 10 ? 'medium' : 'low';
function abuseCell(r) {
  if (r.abuse_score == null) return h('td', { class: 'stack' }, errFor(r, 'AbuseIPDB') || dash(null));
  return h('td', { class: 'stack' },
    h('span', { class: riskClass(abuseRisk(r.abuse_score)) }, `${r.abuse_score}%`),
    h('small', { class: 'muted' }, `${r.abuse_reports ?? 0} reports`));
}

function renderRows() {
  const showDay = state.day === 'all';
  $$('.col-day').forEach(el => el.hidden = !showDay);
  if (!rows.length) { $('#rows').replaceChildren(emptyState()); renderPager(); renderBulk(); return; }
  const out = [];
  for (const r of rows) {
    const tr = h('tr', {
      class: 'row' + (selected.has(r.id) ? ' is-selected' : '') + (r.verdict ? ' is-decided' : ''), tabindex: '-1', 'data-id': r.id,
      'aria-keyshortcuts': 'J K W U R X',
      'aria-selected': String(selected.has(r.id)),
      onfocus: () => { focusId = r.id; },
      onclick: e => { if (!e.target.closest('button, a, input')) tr.focus(); },
    },
      h('td', { class: 'col-sel' }, h('input', { type: 'checkbox', checked: selected.has(r.id), tabindex: '-1', 'aria-label': `Select ${r.blockedaddr}`,
        onchange: e => toggleSelect(r.id, e.target.checked) })),
      h('td', { class: 'col-ip fig' }, r.blockedaddr),
      showDay && h('td', { class: 'fig muted' }, r.check_date),
      h('td', {}, r.status === 'skipped' ? h('span', { class: 'muted' }, 'Not looked up')
        : r.status === 'pending' ? h('span', { class: 'muted' }, 'Checking')
        : h('span', { class: riskClass(r.risk) }, r.risk === 'error' ? 'lookup failed' : r.risk)),
      h('td', { class: 'fig' }, r.score && r.score !== '-' ? r.score : ''),
      h('td', { class: 'col-wrap', title: r.proxies || '' }, r.proxies && r.proxies !== 'No Proxies' ? r.proxies.replace(/,/g, ', ') : h('span', { class: 'muted' }, r.proxies ? 'None' : '')),
      trunc(r.isp),
      trunc(r.org),
      h('td', {}, r.country || ''),
      trunc(r.svr_hostname),
      trunc(r.status === 'error' ? null : r.hostname),
      trunc(r.dest_owner),
      h('td', {}, r.fraud || ''),
      trunc(r.service),
      h('td', { class: 'fig when' }, dash(r.snaptime)),
      h('td', { class: 'fig when' }, dash(r.verdict_at && r.verdict_at.replace('T', ' '))),
      abuseCell(r),
      h('td', { class: 'cell-trunc stack' }, dash(r.usage_type), r.abuse_listed === 'YES' && h('small', { class: 'listed-ok' }, 'AbuseIPDB whitelisted')),
      trunc(r.abuse_domain),
      h('td', { class: 'cell-hosts stack', title: (r.shodan_hostnames || '').replace(/,/g, ', ') },
        r.shodan_hostnames == null && errFor(r, 'Shodan') || list(r.shodan_hostnames)),
      otxCell(r),
      stCell(r),
      h('td', { class: 'tag-cell col-verdict' }, tagCell(r)),
      h('td', { class: 'reason-cell col-reason' }, reasonCell(r)),
    );
    out.push(tr);
    delete r._new;
  }
  $('#rows').replaceChildren(...out);
  renderPager();
  renderBulk();
  const keep = focusId != null && $(`tr.row[data-id="${focusId}"]`);
  if (keep && document.activeElement === document.body) keep.focus({ preventScroll: true });
}

function renderPager() {
  const size = +state.size, page = +state.page;
  const from = total ? page * size + 1 : 0, to = Math.min(total, (page + 1) * size);
  $('#range').textContent = `${from}–${to} of ${total}`;
  $('#prev').disabled = page === 0;
  $('#next').disabled = to >= total;
  $('#select-all').checked = rows.length > 0 && rows.every(r => selected.has(r.id));
  for (const th of $$('#grid th[data-sort]')) {
    const key = th.dataset.sort;
    const active = state.sort === key;
    if (active) th.setAttribute('aria-sort', state.dir === 'asc' ? 'ascending' : 'descending'); else th.removeAttribute('aria-sort');
    const btn = th.querySelector('button');
    btn.querySelector('svg')?.remove();
    if (active) btn.append(svg(state.dir === 'asc' ? ICON_UP : ICON_DOWN));
  }
}

function toggleSelect(id, on) {
  on ? selected.add(id) : selected.delete(id);
  $(`tr.row[data-id="${id}"]`)?.classList.toggle('is-selected', on);
  const cb = $(`tr.row[data-id="${id}"] input[type=checkbox]`);
  if (cb) cb.checked = on;
  $('#select-all').checked = rows.length > 0 && rows.every(r => selected.has(r.id));
  renderBulk();
}

function renderBulk() {
  $('#bulk').hidden = selected.size === 0;
  $('#bulk-count').textContent = `${selected.size} selected`;
}

async function setVerdict(ids, verdict) {
  try {
    const res = await postJSON('/api/verdict', { ids, verdict });
    const names = [];
    for (const r of rows) if (ids.includes(r.id)) { r.verdict = verdict; r.verdict_at = res.verdict_at; r._new = !!verdict; names.push(r.blockedaddr); }
    renderRows();
    const what = verdict === 'block' ? 'Blocked' : verdict === 'whitelist' ? 'Whitelisted' : 'Cleared verdict for';
    announce(`${what} ${names.length > 1 ? names.length + ' rows' : names[0] || ids.length + ' rows'}.`);
    loadBatches();
    return true;
  } catch (e) {
    announce(`Verdict not saved: ${e.message}`, true);
    return false;
  }
}

function announce(text, isError) {
  const m = $('#live');
  m.textContent = text; m.className = 'msg' + (isError ? ' is-error' : '');
}

// ---------- keyboard tagging ----------
function rowEls() { return $$('#rows tr.row'); }
function moveFocus(delta) {
  const list = rowEls();
  if (!list.length) return;
  const i = list.indexOf(document.activeElement.closest?.('tr.row'));
  const next = list[Math.max(0, Math.min(list.length - 1, i < 0 ? 0 : i + delta))];
  next.focus();
  next.scrollIntoView({ block: 'nearest' });
}
document.addEventListener('keydown', async e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const typing = e.target.closest('input, select, textarea');
  if (e.key === '/' && !typing) { e.preventDefault(); $('#q').focus(); return; }
  if (e.key === 'Escape' && e.target === $('#q')) { $('#q').blur(); moveFocus(0); return; }
  if (typing) return;
  const row = document.activeElement.closest?.('tr.row');
  const id = row ? +row.dataset.id : null;
  const r = rows.find(x => x.id === id);
  switch (e.key.toLowerCase()) {
    case 'j': case 'arrowdown': e.preventDefault(); moveFocus(1); break;
    case 'k': case 'arrowup': e.preventDefault(); moveFocus(-1); break;
    case 'r': if (r) { e.preventDefault(); row.querySelector('.reason-input')?.focus(); } break;
    case 'x': case ' ': if (r) { e.preventDefault(); toggleSelect(id, !selected.has(id)); } break;
    case 'w': case 'u': {
      if (!r || r.blocked === 'YES') return;
      e.preventDefault();
      const v = { w: 'whitelist', u: null }[e.key.toLowerCase()];
      const ids = selected.has(id) && selected.size > 1 ? [...selected] : [id];
      const idx = rowEls().indexOf(row);
      if (await setVerdict(ids, v)) {
        // In the awaiting queue the row leaves; keep the cursor at the same position.
        if (state.v === 'awaiting' && v) { selected.clear(); await loadRows({ quiet: true }); const list = rowEls(); list[Math.min(idx, list.length - 1)]?.focus(); }
        else { $(`tr.row[data-id="${id}"]`)?.focus(); if (v) moveFocus(1); }
      }
    }
  }
});

// ---------- controls ----------
function syncControls() {
  $('#day').value = state.day;
  $('#q').value = state.q;
  $('#risk').value = state.risk;
  $('#size').value = state.size;
  for (const b of $$('#verdict-filter button')) b.setAttribute('aria-pressed', String(b.dataset.v === state.v));
  renderTally();
}

function updateExports() {
  $('#export').href = '/export?' + queryParams();
  const p = new URLSearchParams({ format: 'whitelist' });
  if (state.day && state.day !== 'all') p.set('check_date', state.day);
  $('#export-white').href = '/export?' + p;
}

for (const th of $$('#grid th[data-sort]')) {
  const label = th.textContent;
  th.replaceChildren(h('button', { type: 'button', onclick: () => {
    if (state.sort === th.dataset.sort) state.dir = state.dir === 'asc' ? 'desc' : 'asc';
    else { state.sort = th.dataset.sort; state.dir = th.dataset.sort === 'risk' || th.dataset.sort === 'score' ? 'desc' : 'asc'; }
    state.page = '0'; loadRows();
  } }, label));
}
$('#day').addEventListener('change', e => { state.day = e.target.value; state.page = '0'; selected.clear(); syncControls(); loadRows(); });
$('#risk').addEventListener('change', e => { state.risk = e.target.value; state.page = '0'; loadRows(); });
$('#size').addEventListener('change', e => { state.size = e.target.value; state.page = '0'; loadRows(); });
let qTimer;
$('#q').addEventListener('input', e => { clearTimeout(qTimer); qTimer = setTimeout(() => { state.q = e.target.value.trim(); state.page = '0'; loadRows(); }, 250); });
$('#verdict-filter').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  state.v = b.dataset.v; state.page = '0'; syncControls(); loadRows();
});
$('#prev').addEventListener('click', () => { state.page = String(Math.max(0, +state.page - 1)); loadRows(); });
$('#next').addEventListener('click', () => { state.page = String(+state.page + 1); loadRows(); });
$('#select-all').addEventListener('change', e => { for (const r of rows) toggleSelect(r.id, e.target.checked); });
$('#bulk').addEventListener('click', async e => {
  const b = e.target.closest('[data-bulk]'); if (!b) return;
  if (await setVerdict([...selected], b.dataset.bulk || null)) { selected.clear(); loadRows({ quiet: true }); }
});
$('#bulk-clear').addEventListener('click', () => { selected.clear(); renderRows(); });

function toggleDrawer(name, force) {
  const panel = $('#' + name), btn = $('#open-' + name);
  const show = force ?? panel.hidden;
  panel.hidden = !show;
  btn.setAttribute('aria-expanded', String(show));
  if (show) panel.querySelector('input')?.focus();
}
$('#open-upload').addEventListener('click', () => { toggleDrawer('settings', false); toggleDrawer('upload'); });
// The bar wraps on phones, so hang the account card from the button itself, not from a fixed bar height.
$('#account-menu').addEventListener('beforetoggle', e => {
  if (e.newState === 'open') e.target.style.top = `${$('.account').getBoundingClientRect().bottom + 6}px`;
});
$('#open-settings').addEventListener('click', () => { $('#account-menu').hidePopover(); toggleDrawer('upload', false); toggleDrawer('settings', true); });

$('#upload-form').addEventListener('submit', async e => {
  e.preventDefault();
  const form = e.target, btn = form.querySelector('[type=submit]'), msg = $('#upload-msg');
  const missing = [...form.querySelectorAll('input[type=file]')].find(i => !i.files.length);
  form.querySelectorAll('input[type=file]').forEach(i => i.setAttribute('aria-invalid', String(!i.files.length)));
  if (missing) { msg.className = 'msg is-error'; msg.textContent = 'Choose both files: the test data CSV and the blocklist CSV.'; missing.focus(); return; }
  btn.disabled = true; btn.setAttribute('aria-busy', 'true'); btn.textContent = 'Uploading';
  msg.className = 'msg'; msg.textContent = '';
  try {
    const j = await api('/upload', { method: 'POST', body: new FormData(form) });
    msg.className = 'msg is-ok';
    msg.textContent = `${j.check_date}: ${j.rows} unique IP:Port, ${j.to_check} sent to Scamalytics. The rest are already on the blocklist.`;
    form.reset();
    form.querySelectorAll('[aria-invalid]').forEach(i => i.removeAttribute('aria-invalid'));
    state.day = j.check_date; state.v = 'awaiting'; state.page = '0'; selected.clear();
    await tick();
    syncControls();
    setTimeout(() => toggleDrawer('upload', false), 2500);
  } catch (err) {
    msg.className = 'msg is-error'; msg.textContent = err.message;
  } finally {
    btn.disabled = false; btn.removeAttribute('aria-busy'); btn.textContent = 'Upload and check';
  }
});

$('#pw-form').addEventListener('submit', async e => {
  e.preventDefault();
  const form = e.target, msg = $('#pw-msg'), f = Object.fromEntries(new FormData(form));
  const fail = (name, text) => {
    form.querySelectorAll('.input').forEach(i => i.removeAttribute('aria-invalid'));
    const input = form.elements[name]; input.setAttribute('aria-invalid', 'true'); input.focus();
    msg.className = 'msg is-error'; msg.textContent = text;
  };
  if (f.new.length < 10) return fail('new', 'New password needs at least 10 characters.');
  if (f.new !== f.repeat) return fail('repeat', 'The two new passwords are different.');
  try {
    await postJSON('/api/password', { current: f.current, new: f.new });
    form.reset(); form.querySelectorAll('.input').forEach(i => i.removeAttribute('aria-invalid'));
    msg.className = 'msg is-ok'; msg.textContent = 'Password changed. Use it next time you sign in.';
  } catch (err) { fail(err.field || 'current', err.message); }
});

// ---------- refresh loop while lookups run ----------
let timer;
async function tick() {
  clearTimeout(timer);
  let busy = false;
  try { busy = await loadBatches(); } catch { /* table shows its own error */ }
  await loadRows({ quiet: rows.length > 0 });
  if (busy) timer = setTimeout(tick, 5000);
}
function refresh() { selected.clear(); tick(); }

syncControls();
tick();
