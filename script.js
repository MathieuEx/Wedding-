// Date du mariage : 23 octobre 2027, heure de Paris (CEST, UTC+2).
// Ajustez l'heure ici si besoin (ex. "T15:00:00+02:00" pour la cérémonie).
const WEDDING_DATE = new Date("2027-10-23T00:00:00+02:00");

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- Compte à rebours ---------- */

const els = {
  days: document.getElementById("days"),
  hours: document.getElementById("hours"),
  minutes: document.getElementById("minutes"),
  seconds: document.getElementById("seconds"),
  countdown: document.querySelector(".countdown"),
  done: document.getElementById("done"),
};

const pad = (n) => String(n).padStart(2, "0");

function setValue(el, value) {
  if (el.textContent === value) return;
  el.textContent = value;
  el.classList.remove("tick");
  void el.offsetWidth; // relance l'animation
  el.classList.add("tick");
}

function tick() {
  const diff = WEDDING_DATE - Date.now();

  if (diff <= 0) {
    els.countdown.hidden = true;
    els.done.hidden = false;
    clearInterval(timer);
    return;
  }

  const s = Math.floor(diff / 1000);
  setValue(els.days, String(Math.floor(s / 86400)));
  setValue(els.hours, pad(Math.floor((s % 86400) / 3600)));
  setValue(els.minutes, pad(Math.floor((s % 3600) / 60)));
  setValue(els.seconds, pad(s % 60));
}

const timer = setInterval(tick, 1000);
tick();

/* ---------- Ajout au calendrier (.ics, journée entière) ---------- */

const ics = [
  "BEGIN:VCALENDAR",
  "VERSION:2.0",
  "PRODID:-//Save the Date//FR",
  "BEGIN:VEVENT",
  "UID:mariage-20271023@save-the-date",
  "DTSTAMP:20260101T000000Z",
  "DTSTART;VALUE=DATE:20271023",
  "DTEND;VALUE=DATE:20271024",
  "SUMMARY:Mariage de Mathieu & Sophie 💍",
  "LOCATION:Domaine de Fourniol\\, 380 Rte de la Fourniol\\, 82240 Septfonds",
  "END:VEVENT",
  "END:VCALENDAR",
].join("\r\n");

document.getElementById("add-calendar").href =
  "data:text/calendar;charset=utf-8," + encodeURIComponent(ics);

function rand(min, max) {
  return min + Math.random() * (max - min);
}
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

/* ---------- Ciel étoilé ----------
   Centaines d'étoiles plus denses en haut du ciel, chacune avec sa taille,
   sa teinte et son propre rythme de scintillement. */

const starCanvas = document.getElementById("stars");
const starCtx = starCanvas.getContext("2d");
let stars = [];

const STAR_TINTS = ["255, 250, 240", "245, 232, 207", "220, 228, 255", "255, 225, 200"];

function makeStars() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  // Le canvas ne couvre que le haut du ciel (60 %), là où sont les étoiles.
  const W = innerWidth, H = innerHeight, CH = Math.ceil(H * 0.6);
  starCanvas.width = W * dpr;
  starCanvas.height = CH * dpr;
  starCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const count = Math.round(Math.min(600, (W * H) / 2500));
  starCanvas.dataset.h = CH;
  stars = [];
  for (let i = 0; i < count; i++) {
    // Densité décroissante vers l'horizon (carré d'un tirage uniforme).
    const y = Math.random() ** 1.8 * H * 0.6;
    const bright = Math.random() < 0.04;
    stars.push({
      x: rand(0, W),
      y,
      r: bright ? rand(1, 1.5) : rand(0.3, 1),
      base: bright ? rand(0.7, 1) : rand(0.2, 0.7) * (1 - y / (H * 0.7)),
      tint: pick(STAR_TINTS),
      phase: rand(0, Math.PI * 2),
      speed: rand(0.4, 2.2),
      bright,
    });
  }
}

function drawStars(t) {
  starCtx.clearRect(0, 0, innerWidth, +starCanvas.dataset.h);
  for (const s of stars) {
    const a = s.base * (0.55 + 0.45 * Math.sin(s.phase + t * s.speed));
    starCtx.fillStyle = `rgba(${s.tint}, ${a.toFixed(3)})`;
    starCtx.beginPath();
    starCtx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
    starCtx.fill();
    if (s.bright) {
      const g = starCtx.createRadialGradient(s.x, s.y, 0, s.x, s.y, s.r * 6);
      g.addColorStop(0, `rgba(${s.tint}, ${(a * 0.35).toFixed(3)})`);
      g.addColorStop(1, `rgba(${s.tint}, 0)`);
      starCtx.fillStyle = g;
      starCtx.beginPath();
      starCtx.arc(s.x, s.y, s.r * 6, 0, Math.PI * 2);
      starCtx.fill();
    }
  }
}

// ~15 images/s suffisent pour un scintillement : économise la batterie.
let lastStarFrame = 0;
function starLoop(now) {
  if (now - lastStarFrame > 66) {
    drawStars(now / 1000);
    lastStarFrame = now;
  }
  requestAnimationFrame(starLoop);
}

/* ---------- Forêt procédurale ----------
   Feuillus : tronc effilé, branches qui se divisent, feuillage en touffes.
   Sapins : étages de branches tombantes et dentelées.
   Chaque plan est une silhouette ; un double décalé vers la lune (en haut
   à droite) dessine un liseré de lumière sur les bords.
   Tous les sous-chemins tournent dans le même sens : avec la règle
   « nonzero », ils s'additionnent sans se trouer. */

const f1 = (n) => n.toFixed(1);

function svgPath(parent, d) {
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", d);
  parent.appendChild(path);
}

// Contour fermé et lissé passant près des points donnés.
function smoothClosed(pts) {
  const n = pts.length;
  const mid = (p, q) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
  const start = mid(pts[n - 1], pts[0]);
  let d = `M${f1(start[0])} ${f1(start[1])} `;
  for (let i = 0; i < n; i++) {
    const p = pts[i], m = mid(p, pts[(i + 1) % n]);
    d += `Q${f1(p[0])} ${f1(p[1])} ${f1(m[0])} ${f1(m[1])} `;
  }
  return d + "Z ";
}

// Touffe de feuillage irrégulière.
function blob(cx, cy, r) {
  const n = r > 12 ? 11 : 8;
  const pts = [];
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    const rr = r * rand(0.72, 1.12);
    pts.push([cx + rr * Math.cos(a), cy + rr * 0.85 * Math.sin(a)]);
  }
  return smoothClosed(pts);
}

// Segment effilé de (x1,y1) à (x2,y2), largeur w1 puis w2.
function taper(x1, y1, x2, y2, w1, w2) {
  const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy) || 1;
  const nx = dy / L, ny = -dx / L;
  return `M${f1(x1 + nx * w1 / 2)} ${f1(y1 + ny * w1 / 2)} L${f1(x2 + nx * w2 / 2)} ${f1(y2 + ny * w2 / 2)} ` +
    `L${f1(x2 - nx * w2 / 2)} ${f1(y2 - ny * w2 / 2)} L${f1(x1 - nx * w1 / 2)} ${f1(y1 - ny * w1 / 2)} Z `;
}

// Branche récursive ; l'angle est mesuré depuis la verticale.
function branch(x, y, angle, len, w, depth, tree) {
  const bend = rand(-0.12, 0.12);
  const mx = x + Math.sin(angle) * len * 0.5, my = y - Math.cos(angle) * len * 0.5;
  const a2 = angle + bend;
  const tx = mx + Math.sin(a2) * len * 0.5, ty = my - Math.cos(a2) * len * 0.5;
  tree.d += taper(x, y, mx, my, w, w * 0.8) + taper(mx, my, tx, ty, w * 0.8, w * 0.55);

  if (depth === 0 || len < 4) {
    if (Math.random() < tree.leafy) {
      tree.d += blob(tx, ty, tree.clump * rand(0.7, 1.25));
      if (Math.random() < 0.6) tree.d += blob(tx + rand(-1, 1) * tree.clump, ty + rand(-0.4, 0.6) * tree.clump, tree.clump * rand(0.5, 0.9));
    }
    return;
  }
  if (depth <= 2 && Math.random() < tree.leafy * 0.7) tree.d += blob(mx, my, tree.clump * rand(0.6, 1));
  const kids = Math.random() < 0.35 ? 3 : 2;
  for (let k = 0; k < kids; k++) {
    const spread = kids === 3 ? (k - 1) * rand(0.35, 0.6) : (k ? 1 : -1) * rand(0.25, 0.6);
    // Les branches remontent légèrement vers la lumière.
    const na = (a2 + spread) * 0.92;
    branch(tx, ty, na, len * rand(0.62, 0.8), w * 0.62, depth - 1, tree);
  }
}

// `s` règle l'épaisseur et l'envergure ; `h` la hauteur du tronc.
// Sur écran étroit, s < h : arbres élancés au lieu de troncs démesurés.
function deciduous(x, H, h, detail, s = h, bias = 0) {
  const tree = { d: "", leafy: rand(0.55, 1), clump: s * rand(0.055, 0.075) };
  const lean = rand(-0.06, 0.06) * s;
  const trunkTop = H - h * rand(0.38, 0.5);
  const tw = Math.max(2, s * rand(0.035, 0.05));
  tree.d += taper(x, H + 2, x + lean, trunkTop, tw * 1.4, tw * 0.75);
  // Évasement des racines.
  tree.d += taper(x - tw * 1.4, H + 2, x, H - s * 0.05, tw * 0.5, tw * 0.6) + taper(x + tw * 1.4, H + 2, x, H - s * 0.05, tw * 0.5, tw * 0.6);
  const mains = Math.round(rand(3, 5));
  for (let i = 0; i < mains; i++) {
    const a = Math.max(-1.2, Math.min(1.2, rand(-0.95, 0.95) * (i === 0 ? 0.2 : 1) + bias));
    branch(x + lean, trunkTop + rand(0, s * 0.08), a, s * rand(0.22, 0.32), tw * 0.7, detail, tree);
  }
  return tree.d;
}

function conifer(x, H, h, s = h) {
  const W = s * rand(0.3, 0.42);
  const tiers = Math.round(rand(9, 14));
  const base = H - h * 0.06, span = h * 0.94, step = span / tiers;
  // Retombée < 0,45 étage : le contour ne se recoupe jamais lui-même.
  const droop = step * rand(0.3, 0.4);
  const tw = Math.max(1.5, s * 0.025);
  const side = (dir) => {
    const pts = [];
    for (let k = 0; k < tiers; k++) {
      const t = k / tiers;
      const y = base - t * span;
      const w = (W / 2) * (1 - t) ** 1.05 * rand(0.78, 1.12);
      pts.push([x + dir * w, y + droop * rand(0.6, 1.1)]);
      pts.push([x + dir * w * rand(0.3, 0.5), y - step * 0.55]);
    }
    return pts;
  };
  const left = side(-1), right = side(1).reverse();
  const pts = [[x - tw, H + 2], [x - tw, base], ...left, [x + rand(-0.5, 0.5), H - h], ...right, [x + tw, base], [x + tw, H + 2]];
  return "M" + pts.map(([px, py]) => `${f1(px)} ${f1(py)}`).join(" L") + " Z ";
}

// Sol ondulé au pied de chaque plan, pour qu'aucun trou ne laisse voir le ciel.
function groundBand(W, H, g) {
  let d = `M0 ${H + 2} L0 ${f1(H - g)} `;
  const n = 8, ph = rand(0, 6);
  for (let i = 1; i <= n; i++) {
    const x = (i / n) * W;
    d += `L${f1(x)} ${f1(H - g * (0.7 + 0.3 * Math.sin(ph + i * 1.7)))} `;
  }
  return d + `L${W} ${H + 2} Z `;
}

// Dessiné en pixels réels pour que les arbres gardent leurs proportions.
function drawForest(svg, { count, minH, maxH, conifer: pCon, rim, detail, sides, ground, cap }) {
  const W = Math.round(svg.clientWidth), H = Math.round(svg.clientHeight);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.replaceChildren();
  let d = ground ? groundBand(W, H, (ground / 100) * H) : "";
  // Moins d'arbres sur petit écran, pour garder la même densité.
  count = Math.max(sides ? count : 4, Math.round(count * Math.min(1, W / 1200)));
  const step = W / count;
  for (let i = 0; i <= count; i++) {
    let x = i * step + rand(-step / 2.5, step / 2.5);
    // Premier plan : de grands arbres seulement sur les bords, pour encadrer la carte.
    let bias = 0;
    if (sides) {
      x = i % 2 ? W - rand(-0.04, sides) * W : rand(-0.04, sides) * W;
      // Couronnes penchées vers l'extérieur : le ciel et la lune restent dégagés.
      bias = i % 2 ? 0.55 : -0.55;
    }
    const h = (rand(minH, maxH) / 100) * H;
    const sc = cap ? Math.min(h, cap * W) : h;
    d += Math.random() < pCon ? conifer(x, H, h, sc) : deciduous(x, H, h, detail, sc, bias);
  }
  addWithRim(svg, d, rim);
}

// Ajoute la silhouette ; le liseré réutilise le même tracé via <use>
// au lieu de le dupliquer (moitié moins de données à garder en mémoire).
let silhouetteId = 0;
function addWithRim(svg, d, rim) {
  const NS = "http://www.w3.org/2000/svg";
  const id = `sil${silhouetteId++}`;
  if (rim) {
    var use = document.createElementNS(NS, "use");
    use.setAttribute("href", `#${id}`);
    use.setAttribute("transform", `translate(${rim} ${-rim * 0.8})`);
    use.setAttribute("class", "rim");
  }
  // La cible existe avant le <use> (certains vieux Safari l'exigent).
  svgPath(svg, d);
  svg.lastChild.id = id;
  if (rim) svg.insertBefore(use, svg.lastChild);
}

const forests = [
  [".forest-distant", { count: 34, minH: 40, maxH: 85, conifer: 0.6, rim: 0, detail: 2, ground: 6 }],
  [".forest-far", { count: 22, minH: 50, maxH: 95, conifer: 0.55, rim: 1.2, detail: 2, ground: 6 }],
  [".forest-mid", { count: 11, minH: 60, maxH: 100, conifer: 0.45, rim: 1.8, detail: 3, ground: 8, cap: 0.5 }],
  [".forest-near", { count: 3, minH: 105, maxH: 140, conifer: 0, rim: 3, detail: 3, sides: 0.12, cap: 0.8 }],
];

// Bande de sol au premier plan : profil bosselé, touffes d'herbe,
// racines qui affleurent et quelques pierres.
function drawGround(svg) {
  const W = Math.round(svg.clientWidth), H = Math.round(svg.clientHeight);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.replaceChildren();
  let d = `M0 ${H + 2} L0 ${f1(H * 0.55)} `;
  const n = Math.max(12, Math.round(W / 40)), ph = rand(0, 6);
  const top = [];
  for (let i = 0; i <= n; i++) {
    const x = (i / n) * W;
    const y = H * (0.5 + 0.12 * Math.sin(ph + i * 0.9) + rand(-0.05, 0.05));
    top.push([x, y]);
    d += `L${f1(x)} ${f1(y)} `;
  }
  d += `L${W} ${H + 2} Z `;
  const yAt = (x) => {
    const i = Math.min(n - 1, Math.floor((x / W) * n));
    const t = (x - top[i][0]) / (top[i + 1][0] - top[i][0]);
    return top[i][1] + (top[i + 1][1] - top[i][1]) * t;
  };
  // Herbes : brins effilés légèrement courbés.
  const tufts = Math.round(W / 14);
  for (let k = 0; k < tufts; k++) {
    const x0 = rand(0, W), y0 = yAt(x0) + 2;
    const blades = Math.round(rand(3, 7));
    for (let b = 0; b < blades; b++) {
      const x = x0 + rand(-5, 5), len = rand(H * 0.12, H * 0.42), a = rand(-0.5, 0.5);
      d += taper(x, y0, x + Math.sin(a) * len, y0 - Math.cos(a) * len, rand(1.2, 2.4), 0.2);
    }
  }
  // Racines : arcs effilés couchés au ras du sol.
  for (let k = 0; k < Math.round(W / 220); k++) {
    const x = rand(0, W), y = yAt(x) + 3, len = rand(30, 70), dir = Math.random() < 0.5 ? -1 : 1;
    d += taper(x, y, x + dir * len * 0.5, y - rand(3, 7), rand(5, 8), 4) + taper(x + dir * len * 0.5, y - 5, x + dir * len, y + 2, 4, 1);
  }
  // Pierres moussues.
  for (let k = 0; k < Math.round(W / 260); k++) {
    const x = rand(0, W), r = rand(5, 11);
    d += blob(x, yAt(x) + r * 0.3, r);
  }
  addWithRim(svg, d, 1.5);
}

function drawForests() {
  for (const [sel, opts] of forests) drawForest(document.querySelector(sel), opts);
  drawGround(document.querySelector(".ground"));
}

drawForests();
makeStars();
if (reduceMotion) drawStars(0);
else requestAnimationFrame(starLoop);

// Redessin après la fin du redimensionnement (pas à chaque pixel).
// La barre d'adresse mobile change la hauteur d'environ 60 à 110 px :
// on l'ignore pour les arbres, mais les étoiles sont toujours recalées.
let lastWidth = innerWidth, lastHeight = innerHeight, resizeTimer;
addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    if (Math.abs(innerWidth - lastWidth) >= 40 || Math.abs(innerHeight - lastHeight) >= 140) {
      lastWidth = innerWidth;
      lastHeight = innerHeight;
      drawForests();
    }
    makeStars();
    if (reduceMotion) drawStars(0);
  }, 150);
});

/* ---------- Feuilles d'automne réalistes ----------
   Chaque feuille est unique : contour généré (érable, chêne, hêtre),
   dégradé de couleurs, nervures, taches et pli de la nervure centrale. */

const fmt = (pts) => "M" + pts.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join(" L") + "Z";

function angleDiff(a, b) {
  let d = a - b;
  while (d > Math.PI) d -= 2 * Math.PI;
  while (d < -Math.PI) d += 2 * Math.PI;
  return d;
}

// Érable : 5 lobes pointus en coordonnées polaires, bord denté.
function mapleShape() {
  const cx = 50, cy = 58, R = 44;
  const lobes = [
    [0, 1, 0.4],
    [0.97, 0.94, 0.37], [-0.97, 0.94, 0.37],
    [1.95, 0.55, 0.3], [-1.95, 0.55, 0.3],
  ].map(([a, len, w]) => [a + rand(-0.07, 0.07), len * rand(0.88, 1.06), w * rand(0.9, 1.1)]);
  const teeth = Math.round(rand(30, 40));
  const pts = [];
  const N = 300;
  for (let i = 0; i < N; i++) {
    const th = (i / N) * 2 * Math.PI;
    let m = 0;
    // Exposant < 2 : pointes de lobes effilées, sinus arrondis.
    for (const [a, len, w] of lobes) m = Math.max(m, len * Math.exp(-(Math.abs(angleDiff(th, a) / w) ** 1.4)));
    const saw = ((th * teeth) / (2 * Math.PI)) % 1;
    let r = R * (0.22 + 0.78 * m + 0.1 * m * saw);
    r *= 1 - 0.55 * Math.exp(-((angleDiff(th, Math.PI) / 0.28) ** 2)); // échancrure du pétiole
    pts.push([cx + r * Math.sin(th), cy - r * Math.cos(th)]);
  }

  const ox = cx, oy = cy + 4;
  let main = "", minor = "";
  for (const [a, len] of lobes) {
    const r = R * (0.22 + 0.78 * len) * 0.9;
    const tx = cx + r * Math.sin(a), ty = cy - r * Math.cos(a);
    main += `M${ox} ${oy} L${tx.toFixed(1)} ${ty.toFixed(1)} `;
    for (const f of [0.35, 0.62]) {
      const px = ox + (tx - ox) * f, py = oy + (ty - oy) * f;
      const L = r * 0.28 * (1 - f * 0.5);
      for (const s of [-0.6, 0.6]) {
        const b = a + s;
        minor += `M${px.toFixed(1)} ${py.toFixed(1)} L${(px + L * Math.sin(b)).toFixed(1)} ${(py - L * Math.cos(b)).toFixed(1)} `;
      }
    }
  }
  return { outline: fmt(pts), main, minor, base: [ox, oy + 2] };
}

// Chêne : lobes arrondis le long de la nervure centrale, plus large vers la pointe.
function oakShape() {
  const top = 8, len = 80, W = rand(24, 30);
  const nl = rand(3.2, 4.2), ph = rand(0, 0.5), phL = ph + rand(0.15, 0.4);
  const lobe = (t, s) => 0.32 + 0.68 * Math.abs(Math.sin(Math.PI * (nl * t + s))) ** 0.6;
  const env = (t) => Math.sin(Math.PI * t ** 0.8) ** 0.8;
  const right = [], left = [];
  const N = 160;
  for (let i = 0; i <= N; i++) {
    const t = i / N, y = top + len * t;
    // Les lobes remontent vers la pointe, comme sur un vrai chêne.
    const wr = W * env(t) * lobe(t, ph), wl = W * env(t) * lobe(t, phL);
    right.push([50 + wr, y - wr * 0.15]);
    left.push([50 - wl, y - wl * 0.15]);
  }
  let minor = "";
  for (const [s, dir] of [[ph, 1], [phL, -1]]) {
    for (let k = 0; k < 8; k++) {
      const t = (k + 0.5 - s) / nl;
      if (t < 0.08 || t > 0.93) continue;
      const y = top + len * t;
      const w = W * env(t) * 0.85;
      minor += `M50 ${(y + 5).toFixed(1)} L${(50 + dir * w).toFixed(1)} ${(y - w * 0.15).toFixed(1)} `;
    }
  }
  return { outline: fmt(right.concat(left.reverse())), main: `M50 ${top + 2} L50 ${top + len}`, minor, base: [50, top + len] };
}

// Hêtre : ovale pointu, bord ondulé, nervures parallèles.
function beechShape() {
  const top = 10, len = 76, W = rand(16, 21), teeth = Math.round(rand(8, 12));
  const env = (t) => Math.sin(Math.PI * t ** 1.25);
  const right = [], left = [];
  const N = 140;
  for (let i = 0; i <= N; i++) {
    const t = i / N, y = top + len * t;
    const w = W * env(t) * (1 + 0.06 * Math.abs(Math.sin(Math.PI * teeth * t)));
    right.push([50 + w, y]);
    left.push([50 - w, y]);
  }
  let minor = "";
  for (let k = 1; k < teeth; k++) {
    const t = k / teeth, y = top + len * t, w = W * env(t) * 0.92;
    minor += `M50 ${(y + 6).toFixed(1)} L${(50 + w).toFixed(1)} ${(y - 2).toFixed(1)} M50 ${(y + 6).toFixed(1)} L${(50 - w).toFixed(1)} ${(y - 2).toFixed(1)} `;
  }
  return { outline: fmt(right.concat(left.reverse())), main: `M50 ${top + 3} L50 ${top + len}`, minor, base: [50, top + len] };
}

const LEAF_TYPES = [
  {
    // Terracotta, orange brûlé, rouille, lie-de-vin et prune, éclairés de crème et d'or.
    weight: 0.5, shape: mapleShape, veins: "rgba(245, 232, 207, .5)",
    palettes: [
      ["#e6b85c", "#c8571e", "#a3401f"], ["#e8957a", "#c4623f", "#8e2a2a"],
      ["#c8571e", "#a3401f", "#6d1f35"], ["#a0384f", "#6d1f35", "#3f1428"],
      ["#f0d49a", "#cc8a2e", "#c4623f"], ["#8e3a5e", "#5e2546", "#3a1430"],
    ],
  },
  {
    // Ocre, rouille et brun prune.
    weight: 0.25, shape: oakShape, veins: "rgba(58, 20, 24, .45)",
    palettes: [
      ["#cc8a2e", "#a3401f", "#5a2418"], ["#d9a35a", "#9a5a2a", "#5e2546"],
      ["#b98030", "#8a4a24", "#4a1a24"],
    ],
  },
  {
    // Ocre doré, crème et terracotta : les feuilles les plus lumineuses.
    weight: 0.25, shape: beechShape, veins: "rgba(109, 31, 53, .35)",
    palettes: [
      ["#f5e8cf", "#e6b85c", "#cc8a2e"], ["#e6b85c", "#cc8a2e", "#a3401f"],
      ["#e8c88a", "#c4623f", "#6d1f35"],
    ],
  },
];

let leafId = 0;

function leafSVG() {
  let roll = Math.random(), type = LEAF_TYPES[0];
  for (const t of LEAF_TYPES) { if ((roll -= t.weight) <= 0) { type = t; break; } }
  const { outline, main, minor, base } = type.shape();
  const [c1, c2, c3] = pick(type.palettes);
  const id = `lf${leafId++}`;
  const blotch = Math.random() < 0.55 ? `<path d="${outline}" fill="url(#${id}b)"/>` : "";
  const [bx, by] = base;
  return `<svg class="leaf-svg" viewBox="0 0 100 110">
  <defs>
    <linearGradient id="${id}g" gradientTransform="rotate(${rand(-70, 70).toFixed(0)} .5 .5)">
      <stop offset="0" stop-color="${c1}"/><stop offset="${rand(0.35, 0.6).toFixed(2)}" stop-color="${c2}"/><stop offset="1" stop-color="${c3}"/>
    </linearGradient>
    <radialGradient id="${id}b" cx="${rand(0.25, 0.75).toFixed(2)}" cy="${rand(0.25, 0.75).toFixed(2)}" r="${rand(0.12, 0.3).toFixed(2)}">
      <stop offset="0" stop-color="#4a1c08" stop-opacity=".6"/><stop offset="1" stop-color="#4a1c08" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="${id}s">
      <stop offset="0" stop-color="#000" stop-opacity=".25"/><stop offset=".49" stop-color="#000" stop-opacity=".05"/>
      <stop offset=".51" stop-color="#fff" stop-opacity=".14"/><stop offset="1" stop-color="#000" stop-opacity=".2"/>
    </linearGradient>
    <clipPath id="${id}c"><path d="${outline}"/></clipPath>
  </defs>
  <path d="M${bx} ${by} q${rand(-3, 3).toFixed(1)} 9 ${rand(-4, 4).toFixed(1)} 16" fill="none" stroke="${c3}" stroke-width="1.8" stroke-linecap="round"/>
  <path d="${outline}" fill="url(#${id}g)" stroke="rgba(60, 20, 5, .4)" stroke-width=".6" stroke-linejoin="round"/>
  ${blotch}
  <g clip-path="url(#${id}c)" fill="none" stroke="${type.veins}" stroke-linecap="round">
    <path d="${minor}" stroke-width=".6"/>
    <path d="${main}" stroke-width="1.2"/>
  </g>
  <path d="${outline}" fill="url(#${id}s)"/>
</svg>`;
}

// Profondeur : petites feuilles lointaines et lentes, grandes feuilles proches, floues et rapides.
const DEPTHS = {
  far:  { size: [14, 22], fall: [17, 26], amp: [15, 35],  cls: "leaf-far" },
  mid:  { size: [24, 38], fall: [11, 17], amp: [30, 70],  cls: "" },
  near: { size: [52, 72], fall: [8, 11],  amp: [60, 120], cls: "leaf-near" },
};

function fallingLeaf(container, depth) {
  const d = DEPTHS[depth];
  const el = document.createElement("div");
  el.className = `leaf ${d.cls}`;
  const fall = rand(...d.fall);
  const sway = rand(2.4, 5);
  const css = {
    "--x": `${rand(-5, 100)}%`,
    "--s": `${rand(...d.size)}px`,
    "--fall": `${fall}s`,
    "--delay": `${-rand(0, fall)}s`,
    "--sway": `${sway}s`,
    "--sway-delay": `${-rand(0, sway)}s`,
    "--amp": `${rand(...d.amp)}px`,
    "--tilt": `${rand(15, 40)}deg`,
    "--spin": `${rand(3, 9)}s`,
    "--spin-dir": Math.random() < 0.5 ? "normal" : "reverse",
    "--ax": rand(0.3, 1).toFixed(2),
    "--ay": rand(-1, 1).toFixed(2),
  };
  for (const [k, v] of Object.entries(css)) el.style.setProperty(k, v);
  el.innerHTML = `<div class="leaf-sway"><div class="leaf-spin">${leafSVG()}</div></div>`;
  container.appendChild(el);
}

if (!reduceMotion) {
  const back = document.querySelector(".leaves");
  for (let i = 0; i < 14; i++) fallingLeaf(back, "far");
  for (let i = 0; i < 12; i++) fallingLeaf(back, "mid");
  const front = document.querySelector(".leaves-front");
  for (let i = 0; i < 3; i++) fallingLeaf(front, "near");
}

// Tapis de feuilles mortes au sol.
const litter = document.querySelector(".leaf-litter");
for (let i = 0; i < 34; i++) {
  const el = document.createElement("div");
  el.className = "litter-leaf";
  el.style.left = `${rand(-3, 100)}%`;
  el.style.bottom = `${rand(-2, 5)}%`;
  el.style.width = `${rand(16, 32)}px`;
  // Écrasée verticalement après rotation : la feuille paraît couchée au sol.
  el.style.transform = `scaleY(${rand(0.45, 0.7).toFixed(2)}) rotate(${rand(0, 360).toFixed(0)}deg)`;
  el.style.filter = `brightness(${rand(0.5, 0.8).toFixed(2)})`;
  el.innerHTML = leafSVG();
  litter.appendChild(el);
}

/* ---------- Lucioles ---------- */

const canvas = document.getElementById("fireflies");
const ctx = canvas.getContext("2d");
let flies = [];

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = innerWidth * dpr;
  canvas.height = innerHeight * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const count = Math.round(Math.min(70, (innerWidth * innerHeight) / 18000));
  flies = Array.from({ length: count }, () => ({
    x: rand(0, innerWidth),
    y: rand(innerHeight * 0.25, innerHeight),
    r: rand(1, 2.4),
    angle: rand(0, Math.PI * 2),
    speed: rand(0.15, 0.5),
    phase: rand(0, Math.PI * 2),
    pulse: rand(0.01, 0.03),
  }));
}

function drawFlies(animate) {
  ctx.clearRect(0, 0, innerWidth, innerHeight);
  for (const f of flies) {
    if (animate) {
      f.angle += rand(-0.15, 0.15);
      f.x += Math.cos(f.angle) * f.speed;
      f.y += Math.sin(f.angle) * f.speed - 0.05;
      f.phase += f.pulse;
      if (f.x < -10) f.x = innerWidth + 10;
      if (f.x > innerWidth + 10) f.x = -10;
      if (f.y < innerHeight * 0.15) f.angle = Math.PI / 2;
      if (f.y > innerHeight + 10) f.y = innerHeight * 0.3;
    }
    const a = 0.35 + 0.65 * Math.abs(Math.sin(f.phase));
    const g = ctx.createRadialGradient(f.x, f.y, 0, f.x, f.y, f.r * 7);
    g.addColorStop(0, `rgba(245, 232, 207, ${a})`);
    g.addColorStop(0.25, `rgba(230, 184, 92, ${a * 0.45})`);
    g.addColorStop(1, "rgba(200, 87, 30, 0)");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(f.x, f.y, f.r * 7, 0, Math.PI * 2);
    ctx.fill();
  }
}

function loop() {
  drawFlies(true);
  requestAnimationFrame(loop);
}

resize();
addEventListener("resize", () => {
  resize();
  if (reduceMotion) drawFlies(false);
});

if (reduceMotion) drawFlies(false);
else loop();
