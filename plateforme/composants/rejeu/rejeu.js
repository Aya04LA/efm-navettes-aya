// Fait avancer les bus d'une journee reelle. L'heure et le retard au premier et au dernier arret sont mesures ;
// entre les deux, la position et le retard sont estimes a vitesse constante sur le trace officiel.
const $ = (i) => document.getElementById(i), T0 = 240, T1 = 1500, TARD = 600, PEU = 300; // minutes, puis secondes
const calme = matchMedia('(prefers-reduced-motion:reduce)').matches, tactile = matchMedia('(pointer:coarse)').matches;
let C = {}, J = null, bus = [], t = 1020 * 60, enMarche = !calme, vitesse = 120, carte = null, plan = null, choisi = null, suivi = false, avant = 0, image = 0, cle = '', theme = '', peints = [], dernier = 0;

// ---------- echanges avec Streamlit ----------
const dire = (type, x) => parent.postMessage({ isStreamlitMessage: true, type, ...x }, '*');
const hauteur = () => dire('streamlit:setFrameHeight', { height: Math.ceil($('app').getBoundingClientRect().height) + 4 });
addEventListener('message', (e) => { if (e.data?.type === 'streamlit:render') recevoir(e.data.args); });

const deux = (n) => String(n).padStart(2, '0'), hhmm = (s) => { const m = Math.floor(s / 60); return `${deux(Math.floor(m / 60) % 24)}:${deux(m % 60)}`; };
const minutes = (s) => { const m = Math.round(s / 60); return m === 0 ? "à l'heure" : m > 0 ? `+${m} min` : `${-m} min d'avance`; };
const couleur = (r) => (r >= TARD ? C.Critique : r >= PEU ? C['Modéré'] : C.Faible);

function recevoir(a) {
  C = a.couleurs; for (const [k, v] of Object.entries(C)) document.documentElement.style.setProperty(`--${k === 'Modéré' ? 'Modere' : k}`, v);
  document.documentElement.style.colorScheme = C.schema; document.body.classList.toggle('sombre', C.schema === 'dark'); $('app').hidden = false; $('date').textContent = a.titre;
  const nouvelle = `${a.date}|${a.journee.lignes.map((l) => l.n)}`, change = nouvelle !== cle, neuf = theme !== C.carte;
  if (a.debut !== recevoir.debut) { recevoir.debut = a.debut; t = a.debut * 60; }
  if (change) { cle = nouvelle; J = a.journee; preparer(); choisir(null); }
  if (neuf || !carte) { theme = C.carte; ouvrirCarte(); } else if (change) { tracer(); cadrer(); }
  affluence(); bouton(); ecrire(true); reveiller(); hauteur();
}

// ---------- donnees ----------
function preparer() {
  for (const l of J.lignes) l.g = l.traces.map((p) => { if (!p) return null; const c = [0]; for (let i = 1; i < p.length; i++) c.push(c[i - 1] + Math.hypot((p[i][0] - p[i - 1][0]) * 111.2, (p[i][1] - p[i - 1][1]) * 82.2)); return { p, c }; });
  bus = J.l.map((l, i) => { const d = J.d[i] ?? 0; return { i, l: J.lignes[l], s: J.s[i], prevu: J.p[i] * 60, fin: (J.p[i] + J.m[i]) * 60, d, mesure: J.d[i] !== null, a: J.a[i], t0: J.p[i] * 60 + d, t1: (J.p[i] + J.m[i]) * 60 + J.a[i] }; });
}
const part = (b, s = t) => (s - b.t0) / (b.t1 - b.t0), retard = (b, s = t) => b.d + (b.a - b.d) * part(b, s), roule = (b, s = t) => s >= b.t0 && s < b.t1;
function lieu(b) { // latitude, longitude et direction, a la distance parcourue
  const { p, c } = b.l.g[b.s], x = Math.min(1, Math.max(0, part(b))) * c[c.length - 1]; let g = 0, d = c.length - 1; while (d - g > 1) { const m = (g + d) >> 1; if (c[m] <= x) g = m; else d = m; }
  const f = (x - c[g]) / (c[d] - c[g] || 1), A = p[g], B = p[d]; return { lat: A[0] + (B[0] - A[0]) * f, lon: A[1] + (B[1] - A[1]) * f, cap: Math.atan2(-(B[0] - A[0]), (B[1] - A[1]) * 0.74), rang: d };
}

// ---------- carte ----------
const VIDE = () => ({ version: 8, sources: {}, layers: [{ id: 'fond', type: 'background', paint: { 'background-color': C.surface2 } }] });
const collection = (lignes) => ({ type: 'FeatureCollection', features: lignes.map((c) => ({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: c.map(([a, o]) => [o, a]) } })) });
async function ouvrirCarte() {
  const nom = theme; let style = VIDE(), rues = true;
  try { const r = await fetch(`https://basemaps.cartocdn.com/gl/${nom === 'carto-positron' ? 'positron' : 'dark-matter'}-gl-style/style.json`, { signal: AbortSignal.timeout(6000) }); if (!r.ok) throw 0; style = await r.json(); } catch { rues = false; }
  if (nom !== theme) return; $('sans-fond').hidden = rues; const vue = carte && { center: carte.getCenter(), zoom: carte.getZoom() }; carte?.remove(); carte = null;
  try {
    const m = new maplibregl.Map({ container: 'carte', style, center: [-71.075, 42.345], zoom: innerWidth < 700 ? 9.8 : 10.7, ...vue, attributionControl: { compact: true }, dragRotate: false, pitchWithRotate: false, touchPitch: false, cooperativeGestures: tactile,
      locale: { 'CooperativeGesturesHandler.MobileHelpText': 'Utilisez deux doigts pour déplacer la carte', 'NavigationControl.ZoomIn': 'Agrandir', 'NavigationControl.ZoomOut': 'Réduire', 'AttributionControl.ToggleAttribution': 'Sources de la carte' } });
    carte = m; m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right'); m.touchZoomRotate.disableRotation(); if (!vue) cadrer(true);
    m.on('load', () => { if (carte === m) { tracer(); peindre(); } }); m.on('move', peindre); m.on('dragstart', () => suivre(false));
    m.on('error', (e) => { if (!m.isStyleLoaded() && rues) $('sans-fond').hidden = false; console.debug(e.error?.message); });
    m.on('click', (e) => { const b = proche(e.point); if (b) choisir(b); }); m.on('mousemove', (e) => bulle(e.point)); m.on('mouseout', () => bulle(null));
  } catch (e) { carte = null; plan = projection(); $('sans-fond').hidden = false; } // sans WebGL : un plan fixe
  peindre();
}
function projection() { // plan fixe, dessine sans WebGL
  const p = J.lignes.flatMap((l) => l.traces.filter(Boolean).flat()); let [a, b, c, d] = [90, -90, 180, -180]; for (const [y, x] of p) { a = Math.min(a, y); b = Math.max(b, y); c = Math.min(c, x); d = Math.max(d, x); }
  const L = $('bus').clientWidth, H = $('bus').clientHeight, e = Math.min((L - 40) / ((d - c) * 0.74), (H - 40) / (b - a)); return ([x, y]) => ({ x: L / 2 + (x - (c + d) / 2) * 0.74 * e, y: H / 2 - (y - (a + b) / 2) * e });
}
const point = (x) => (carte ? carte.project(x) : plan(x));
function tracer() {
  if (!carte) { plan = projection(); return; } if (!carte.isStyleLoaded() && !carte.getSource('lignes')) return; const d = collection(J.lignes.flatMap((l) => l.traces.filter(Boolean)));
  if (carte.getSource('lignes')) { carte.getSource('lignes').setData(d); return; }
  carte.addSource('lignes', { type: 'geojson', data: d }); carte.addSource('trajet', { type: 'geojson', data: collection([]) });
  const w = (k) => ['interpolate', ['linear'], ['zoom'], 10, 1.2 * k, 14, 4 * k], rond = { 'line-cap': 'round', 'line-join': 'round' };
  carte.addLayer({ id: 'lignes', type: 'line', source: 'lignes', layout: rond, paint: { 'line-color': C.neutre, 'line-width': w(1), 'line-opacity': 0.55 } }); carte.addLayer({ id: 'trajet', type: 'line', source: 'trajet', layout: rond, paint: { 'line-color': C.accent2, 'line-width': w(2.2) } }); surligner();
}
function surligner() { carte?.getSource('trajet')?.setData(collection(choisi ? [choisi.l.traces[choisi.s]] : [])); }
function cadrer(net) {
  if (!carte) { plan = projection(); return; } if (J.lignes.length > 12) { if (!net) carte.easeTo({ center: [-71.075, 42.345], zoom: innerWidth < 700 ? 9.8 : 10.7, animate: !calme }); return; }
  const b = new maplibregl.LngLatBounds(); for (const l of J.lignes) for (const p of l.traces) p?.forEach(([a, o]) => b.extend([o, a])); if (!b.isEmpty()) carte.fitBounds(b, { padding: 46, animate: !calme && !net, maxZoom: 14 });
}

// ---------- dessin ----------
function peindre() {
  if (!J || (!carte && !plan)) return; const k = $('bus'), L = k.clientWidth, H = k.clientHeight, e = devicePixelRatio || 1; if (k.width !== Math.round(L * e)) k.width = Math.round(L * e); if (k.height !== Math.round(H * e)) k.height = Math.round(H * e);
  const g = k.getContext('2d'); g.setTransform(e, 0, 0, e, 0, 0); g.clearRect(0, 0, L, H); peints = [];
  if (!carte) { g.strokeStyle = C.neutre; g.globalAlpha = 0.6; for (const l of J.lignes) for (const p of l.traces) if (p) { g.beginPath(); p.forEach(([a, o], i) => { const q = plan([o, a]); if (i) g.lineTo(q.x, q.y); else g.moveTo(q.x, q.y); }); g.stroke(); } g.globalAlpha = 1; }
  const z = carte?.getZoom() ?? 10.7, large = z >= 12.4 || J.lignes.length <= 6, r = Math.max(3.6, Math.min(6, (z - 7.4) * 1.35)), route = bus.filter((b) => roule(b)).sort((a, b) => (a === choisi) - (b === choisi) || retard(a) - retard(b));
  for (const b of route) {
    const q = lieu(b), { x, y } = point([q.lon, q.lat]); if (x < -30 || y < -30 || x > L + 30 || y > H + 30) continue; const w = retard(b), c = couleur(w); peints.push({ b, x, y });
    if (b === choisi) { g.beginPath(); g.arc(x, y, large ? 24 : 15, 0, 7); g.fillStyle = C.accent2; g.globalAlpha = 0.3; g.fill(); g.globalAlpha = 1; }
    g.lineWidth = 1.5; g.strokeStyle = C.surface;
    if (large || b === choisi) { // etiquette avec le numero, et une fleche dans le sens de la marche
      g.font = '800 12px Manrope,sans-serif'; const n = b.l.n, l = Math.max(24, g.measureText(n).width + 12); g.save(); g.translate(x, y); g.rotate(q.cap); g.beginPath(); const u = Math.abs(Math.cos(q.cap)) * (l / 2 - 9) + 10; g.moveTo(u + 8, 0); g.lineTo(u, -6); g.lineTo(u, 6); g.closePath(); g.fillStyle = c; g.fill(); g.restore();
      g.beginPath(); g.roundRect(x - l / 2, y - 10, l, 20, 7); g.fillStyle = c; g.fill(); g.stroke(); g.fillStyle = C.schema === 'dark' ? '#0b1022' : '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(n, x, y + 0.5);
    } else { g.beginPath(); g.arc(x, y, w >= TARD ? r * 1.4 : r, 0, 7); g.fillStyle = c; g.fill(); g.stroke(); }
  }
}
const proche = (p) => { let m = null, d = tactile ? 26 : 16; for (const q of peints) { const e = Math.hypot(q.x - p.x, q.y - p.y); if (e <= d) { d = e; m = q.b; } } return m; };
function bulle(p) { const b = p && proche(p), o = $('bulle'); o.hidden = !b; if (carte) carte.getCanvas().style.cursor = b ? 'pointer' : ''; if (b) { const q = peints.find((x) => x.b === b); o.textContent = `Ligne ${b.l.n} vers ${b.l.vers[b.s]} · ${minutes(retard(b))}`; o.style.left = `${Math.min(Math.max(q.x, 120), $('bus').clientWidth - 120)}px`; o.style.top = `${Math.max(q.y, 46)}px`; } }

// ---------- affluence de la journee ----------
function affluence() {
  const k = $('affluence'), L = k.clientWidth, H = 58, e = devicePixelRatio || 1, n = 126; if (!L) return; k.width = L * e; k.height = H * e; const g = k.getContext('2d'); g.scale(e, e); const tot = new Array(n).fill(0), tard = new Array(n).fill(0);
  for (const b of bus) for (let i = Math.max(0, Math.ceil((b.t0 / 60 - T0 - 5) / 10)); i < n; i++) { const s = (T0 + i * 10 + 5) * 60; if (s >= b.t1) break; if (s >= b.t0) { tot[i]++; if (retard(b, s) >= TARD) tard[i]++; } }
  const m = Math.max(1, ...tot), w = L / n; tot.forEach((v, i) => { const h = (v / m) * (H - 6), q = (tard[i] / m) * (H - 6); g.fillStyle = C.total; g.beginPath(); g.roundRect(i * w + 0.5, H - h, w - 1, h, [2, 2, 0, 0]); g.fill(); g.fillStyle = C.Critique; g.fillRect(i * w + 0.5, H - q, w - 1, q); });
  const h = $('heures'), pas = L < 520 ? 4 : 2; if (h.dataset.pas !== String(pas)) { h.dataset.pas = pas; h.replaceChildren(...[...Array(21).keys()].map((i) => i + 4).filter((x) => x % pas === 0 && x > 4).map((x) => { const b = document.createElement('button'); b.textContent = x === 24 ? 'minuit' : `${x} h`; b.setAttribute('aria-label', `Aller à ${b.textContent}`); b.style.left = `${((x * 60 - T0) / (T1 - T0)) * 100}%`; b.onclick = () => aller(x * 60); return b; })); }
}

// ---------- textes ----------
const mettre = (e, x) => { if (e.textContent !== x) e.textContent = x; };
for (let i = 0; i < 7; i++) { const li = document.createElement('li'), b = document.createElement('button'); b.append(...['b', 'span', 'em'].map((x) => document.createElement(x))); b.onclick = () => choisir(b.bus); li.append(b); $('pires').append(li); }
function ecrire(force) {
  mettre($('horloge'), hhmm(t)); $('curseur').value = t / 60; $('curseur').setAttribute('aria-valuetext', hhmm(t)); const ici = performance.now(); if (!force && ici - dernier < 350) return; dernier = ici;
  const route = bus.filter((b) => roule(b)), tard = route.filter((b) => retard(b) >= TARD).sort((a, b) => retard(b) - retard(a)); mettre($('n-route'), String(route.length)); mettre($('n-tard'), String(tard.length));
  const liste = $('pires'); $('aucun').hidden = tard.length > 0;
  if (force || !liste.matches(':hover,:focus-within')) [...liste.children].forEach((li, i) => { const b = tard[i], k = li.firstChild; li.hidden = !b; if (!b) return; k.bus = b; mettre(k.children[0], b.l.n); mettre(k.children[1], `vers ${b.l.vers[b.s]}`); mettre(k.children[2], minutes(retard(b))); });
  if (choisi) fiche();
}
function fiche() {
  const b = choisi, fini = t >= b.t1, pas = t < b.t0; mettre($('f-titre'), `Bus de la ligne ${b.l.n}`); mettre($('f-vers'), `vers ${b.l.vers[b.s]}`); $('f-avance').style.width = `${Math.min(100, Math.max(0, part(b) * 100))}%`;
  const L = [['Départ', b.mesure ? hhmm(b.t0) : hhmm(b.prevu), b.mesure ? `prévu à ${hhmm(b.prevu)} · ${minutes(b.d)}` : 'heure prévue : le départ réel n\'a pas été mesuré'], [fini ? 'Terminé' : pas ? 'Pas encore parti' : 'En ce moment (estimé)', fini || pas ? '' : minutes(retard(b)), ''], ['Arrivée', hhmm(b.t1), `prévue à ${hhmm(b.fin)} · ${minutes(b.a)}`]];
  const d = $('f-detail'); if (!d.children.length) L.forEach(() => { const x = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd'); dd.append(document.createElement('b'), document.createElement('span')); x.append(dt, dd); d.append(x); });
  L.forEach(([a, v, n], i) => { const x = d.children[i]; mettre(x.children[0], a); mettre(x.children[1].children[0], v); mettre(x.children[1].children[1], n); });
}
function choisir(b) { choisi = b; $('fiche').hidden = !b; $('liste').hidden = !!b; surligner(); suivre(!!b); if (b) { if (carte && carte.getZoom() < 12.5) carte.jumpTo({ zoom: 12.8 }); if (enMarche && vitesse > 120) allure(120); } ecrire(true); reveiller(); hauteur(); }
function suivre(x) { suivi = x && !!choisi; $('suivre').textContent = suivi ? 'Ne plus suivre ce bus' : 'Suivre ce bus'; reveiller(); }

// ---------- commandes ----------
function bouton() { const fini = t >= T1 * 60; $('dessin').setAttribute('d', fini ? 'M12 5V1L7 6l5 5V7a6 6 0 11-6 6H4a8 8 0 108-8z' : enMarche ? 'M6 4h4v16H6zM14 4h4v16h-4z' : 'M7 4l13 8-13 8z'); $('jouer').setAttribute('aria-label', fini ? 'Recommencer la journée' : enMarche ? 'Pause' : 'Lecture'); }
function allure(v) { vitesse = v; document.querySelector(`.vitesse input[value="${v}"]`).checked = true; }
function aller(m) { t = Math.min(T1, Math.max(T0, m)) * 60; ecrire(true); bouton(); reveiller(); }
$('jouer').onclick = () => { if (t >= T1 * 60) { t = 300 * 60; enMarche = true; } else enMarche = !enMarche; bouton(); ecrire(true); reveiller(); };
$('curseur').oninput = (e) => aller(+e.target.value); $('fermer').onclick = () => { choisir(null); cadrer(); $('pires').querySelector('li:not([hidden]) button')?.focus(); }; $('suivre').onclick = () => suivre(!suivi);
document.querySelectorAll('.vitesse input').forEach((i) => { i.onchange = () => { vitesse = +i.value; }; });
function reveiller() { if (!image && J) { avant = performance.now(); image = requestAnimationFrame(avancer); } }
function avancer(n) {
  image = 0; const dt = Math.min(0.1, (n - avant) / 1000); avant = n; if (enMarche) { t = Math.min(T1 * 60, t + dt * vitesse); if (t >= T1 * 60) { enMarche = false; bouton(); } }
  if (suivi && carte && roule(choisi)) { const q = lieu(choisi); carte.setCenter([q.lon, q.lat]); } else peindre(); ecrire(!enMarche); if (enMarche) image = requestAnimationFrame(avancer);
}
let large = 0; new ResizeObserver(() => { hauteur(); if (innerWidth !== large) { large = innerWidth; if (J) { affluence(); if (!carte && plan) plan = projection(); peindre(); } } }).observe($('app'));
document.fonts?.ready.then(() => J && peindre()); dire('streamlit:componentReady', { apiVersion: 1 });
