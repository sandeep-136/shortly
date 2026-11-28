const $ = (id) => document.getElementById(id);
let token = localStorage.getItem('shortly_owner');
if (!token) {
  token = (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now());
  localStorage.setItem('shortly_owner', token);
}
const H = { 'X-Owner': token, 'Content-Type': 'application/json' };
function el(tag, cls, text) { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
function msg(t, err) { $('msg').textContent = t || ''; $('msg').classList.toggle('err', !!err); }

async function api(path, opts) {
  const r = await fetch(path, Object.assign({ headers: H }, opts));
  if (r.status === 204) return null;
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.detail || 'Something went wrong.');
  return d;
}

async function loadLinks() {
  const links = await api('/api/links');
  const box = $('links'); box.innerHTML = '';
  if (!links.length) { box.appendChild(el('p', 'muted', 'No links yet.')); return; }
  for (const l of links) {
    const d = el('div', 'link');
    const a = el('a', 'short', l.short_url.replace(/^https?:\/\//, '')); a.href = l.short_url; a.target = '_blank'; a.rel = 'noopener';
    d.appendChild(a); d.appendChild(el('p', 'long', l.url));
    const row = el('div', 'row');
    row.appendChild(el('span', 'pill', l.clicks + ' click' + (l.clicks === 1 ? '' : 's')));
    const copy = el('button', 'ghost', 'Copy');
    copy.onclick = async () => { try { await navigator.clipboard.writeText(l.short_url); copy.textContent = 'Copied'; } catch { copy.textContent = 'Copy failed'; } setTimeout(() => copy.textContent = 'Copy', 1500); };
    const st = el('button', 'ghost', 'Stats'); st.onclick = () => showStats(l.code);
    const del = el('button', 'danger', 'Delete');
    del.onclick = async () => { if (!confirm('Delete this link?')) return; await api('/api/links/' + l.code, { method: 'DELETE' }); $('stats-card').classList.add('hidden'); loadLinks(); };
    row.append(copy, st, del); d.appendChild(row); box.appendChild(d);
  }
}

function bars(box, items) {
  box.innerHTML = '';
  if (!items.length) { box.appendChild(el('p', 'muted small', 'No clicks yet.')); return; }
  const max = Math.max(...items.map(i => i.clicks));
  for (const i of items) {
    const r = el('div', 'bar'); r.appendChild(el('span', 'name', i.name));
    const t = el('div', 'track'); const f = el('div', 'fill'); f.style.width = Math.max(4, i.clicks / max * 100) + '%'; t.appendChild(f);
    r.appendChild(t); r.appendChild(el('span', '', String(i.clicks))); box.appendChild(r);
  }
}

async function showStats(code) {
  const s = await api('/api/links/' + code + '/stats');
  $('stats-card').classList.remove('hidden');
  $('stats-title').textContent = 'Stats for /' + s.code;
  $('stats-url').textContent = s.url;
  const chips = $('stats-chips'); chips.innerHTML = '';
  const c = el('span', 'chip'); c.innerHTML = '<strong>' + s.total_clicks + '</strong> total clicks'; chips.appendChild(c);
  const ns = 'http://www.w3.org/2000/svg', W = 700, Hh = 110, days = s.last_14_days, bw = W / days.length;
  const max = Math.max(1, ...days.map(d => d.clicks));
  const svg = document.createElementNS(ns, 'svg'); svg.setAttribute('viewBox', '0 0 ' + W + ' ' + (Hh + 20)); svg.setAttribute('width', '100%');
  days.forEach((d, i) => {
    const h = d.clicks ? Math.max(4, d.clicks / max * Hh) : 1;
    const r = document.createElementNS(ns, 'rect');
    r.setAttribute('x', i * bw + 2); r.setAttribute('y', Hh - h); r.setAttribute('width', bw - 4); r.setAttribute('height', h); r.setAttribute('rx', 3);
    r.setAttribute('fill', d.clicks ? '#7c5cff' : '#252a35');
    const t = document.createElementNS(ns, 'title'); t.textContent = d.date + ': ' + d.clicks; r.appendChild(t); svg.appendChild(r);
    if (i === 0 || i === days.length - 1) {
      const x = document.createElementNS(ns, 'text'); const last = i === days.length - 1;
      x.setAttribute('x', last ? W : 0); x.setAttribute('y', Hh + 15); x.setAttribute('fill', '#8d96a7'); x.setAttribute('font-size', 11);
      x.setAttribute('text-anchor', last ? 'end' : 'start'); x.textContent = d.date.slice(5); svg.appendChild(x);
    }
  });
  $('chart').innerHTML = ''; $('chart').appendChild(svg);
  bars($('devices'), s.devices); bars($('refs'), s.referrers);
  $('stats-card').scrollIntoView({ behavior: 'smooth' });
}

$('form').addEventListener('submit', async (e) => {
  e.preventDefault(); msg('');
  try {
    const l = await api('/api/links', { method: 'POST', body: JSON.stringify({ url: $('url').value, alias: $('alias').value }) });
    $('url').value = ''; $('alias').value = ''; msg('Created ' + l.short_url.replace(/^https?:\/\//, ''));
    loadLinks();
  } catch (err) { msg(err.message, true); }
});
loadLinks();
