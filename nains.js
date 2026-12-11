/* Nains aquarelle animés (pantins 2D animés dans Blender, voir outils/nains/).

   Pour chaque bosquet : [SVG du bosquet] → [canvas des nains] → [copie du bosquet
   ne gardant que les amanites de premier plan]. Les deux nouvelles couches ont
   la même classe CSS que le bosquet, donc la même taille et la même place sur
   tous les écrans.

   Chargement progressif : les nains vectoriels restent affichés tant que les
   planches ne sont pas téléchargées et décodées ; ils ne sont remplacés qu'une
   fois tout prêt (aucune image vide, aucun clignotement). En cas d'échec, les
   nains vectoriels restent en place. */
(() => {
  "use strict";
  const grovesOk = document.querySelector(".grove-left") && document.querySelector(".grove-right");
  if (!grovesOk || !("createImageBitmap" in window) || !("ResizeObserver" in window)) return;

  const GROUND = 148.6;               // ligne du sol dans le repère des bosquets (0 0 240 150)
  const U0 = -110, U1 = 240;          // étendue horizontale du canvas, en unités du bosquet
  // Passage d'une pose à l'autre : coupe adoucie, trop courte pour voir deux nains superposés
  // (les poses du dormeur viennent d'aquarelles différentes, qui ne se recouvrent pas).
  const XF = 0.07;                    // durée du fondu (s)
  const SETTLE = 0.3;                 // la nouvelle pose glisse de « dx » jusqu'à sa place (s)
  const V = "20261211e";              // à changer quand les planches changent (cache du navigateur)
  const DRINKER = { x: 64, w: 89.4, h: 128 };          // buveur : pose de 447 × 640
  const SLEEPER = { x: 64, w: 89.3, h: 115 };
  const ZX = 84, ZY = 104;            // départ des « zZz » (au-dessus du dormeur couché)

  const clamp01 = (v) => Math.min(Math.max(v, 0), 1);
  const smooth = (k) => { k = clamp01(k); return k * k * (3 - 2 * k); };
  const bell = (k) => Math.sin(Math.PI * clamp01(k));

  /* Planches : téléchargées puis décodées hors du fil principal (Blob → ImageBitmap). */
  async function loadBank(man, names) {
    const entries = await Promise.all(names.map((n) => [n, man[n]]).map(async ([n, m]) => {
      const r = await fetch(`${m.file}?v=${V}`);
      if (!r.ok) throw new Error(m.file);
      return [n, await createImageBitmap(await r.blob())];
    }));
    return { man, bmp: Object.fromEntries(entries) };
  }

  /* Segment : un clip joué à partir de « from » secondes, à la vitesse « rate »
     (0 = image fixe). Les poses ne s'enchaînent qu'entre images qui se superposent
     presque (mêmes aquarelles ou silhouettes très proches) : sinon le fondu montre
     deux nains l'un sur l'autre. */
  const clipTime = (s, u) => (s.from || 0) + u * (s.rate ?? 1);
  function timeline(segs) {
    let t = 0;
    for (const s of segs) { s.start = t; t += s.dur; }
    return { segs, total: t };
  }
  function segAt(tl, T) {
    const t = ((T % tl.total) + tl.total) % tl.total;
    const k = tl.segs.findIndex((s) => t < s.start + s.dur);
    return { cur: tl.segs[k], prev: tl.segs[(k - 1 + tl.segs.length) % tl.segs.length], u: t - tl.segs[k].start };
  }

  /* Couche canvas posée sur un bosquet, et copie des amanites de premier plan. */
  function makeLayer(grove, frontSelector, onResize) {
    const wrap = document.createElement("div");
    wrap.className = grove.getAttribute("class") + " nains-layer";
    wrap.setAttribute("aria-hidden", "true");
    const cv = document.createElement("canvas");
    cv.style.left = `${(U0 / 240) * 100}%`;
    cv.style.width = `${((U1 - U0) / 240) * 100}%`;
    wrap.appendChild(cv);
    grove.after(wrap);
    const front = grove.cloneNode(true);
    const keep = new Set(front.querySelectorAll(frontSelector));
    for (const n of [...front.children]) if (!keep.has(n)) n.remove();
    front.classList.add("nains-front");
    wrap.after(front);
    for (const n of grove.querySelectorAll(frontSelector)) n.classList.add("nains-behind");
    const ctx = cv.getContext("2d");
    const fit = () => {
      const r = cv.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.max(1, Math.round(r.width * dpr)), h = Math.max(1, Math.round(r.height * dpr));
      if (w !== cv.width || h !== cv.height) { cv.width = w; cv.height = h; onResize(); }
    };
    new ResizeObserver(fit).observe(cv);
    fit();
    return { cv, ctx, get k() { return cv.width / (U1 - U0); } };
  }

  /* Dessine l'image p (fractionnaire) d'un clip, fondue avec la suivante. */
  function drawClip(L, bank, name, p, loop, box, flip, alpha) {
    const bmp = bank.bmp[name], m = bank.man[name];
    if (!bmp || alpha <= 0) return;
    const ctx = L.ctx, k = L.k;
    if (loop) p = ((p % m.n) + m.n) % m.n; else p = Math.min(Math.max(p, 0), m.n - 1);
    const i = Math.floor(p), j = loop ? (i + 1) % m.n : Math.min(i + 1, m.n - 1), f = p - i;
    const dx = (box.x - U0) * k, dy = box.y * k, dw = box.w * k, dh = box.h * k;
    const cols = m.cols || m.n;
    const sx = (n) => (n % cols) * m.fw, sy = (n) => Math.floor(n / cols) * m.fh;
    ctx.save();
    if (flip) { ctx.translate(2 * (box.x + box.w / 2 - U0) * k, 0); ctx.scale(-1, 1); }
    // L'image du dessous reste opaque jusqu'à mi-chemin : pas de transparence parasite.
    ctx.globalAlpha = alpha * (f < 0.5 ? 1 : 2 * (1 - f));
    ctx.drawImage(bmp, sx(i), sy(i), m.fw, m.fh, dx, dy, dw, dh);
    if (f > 0 && j !== i) {
      ctx.globalAlpha = alpha * (f < 0.5 ? 2 * f : 1);
      ctx.drawImage(bmp, sx(j), sy(j), m.fw, m.fh, dx, dy, dw, dh);
    }
    ctx.restore();
  }

  function drawShadow(L, cx, rx, alpha) {
    if (alpha <= 0) return;
    const ctx = L.ctx, k = L.k;
    ctx.save();
    ctx.translate((cx - U0) * k, GROUND * k);
    ctx.scale(rx * k, 3.2 * k);
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, "rgba(7,2,10,.75)");
    g.addColorStop(0.6, "rgba(7,2,10,.35)");
    g.addColorStop(1, "rgba(7,2,10,0)");
    ctx.globalAlpha = alpha;
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(0, 0, 1, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  /* Un personnage sur sa chronologie ; la pose précédente s'efface pendant que la nouvelle arrive. */
  function drawActor(L, bank, actor, tl, T) {
    const { cur, prev, u } = segAt(tl, T);
    let tx = 0, op = cur.hidden ? 0 : 1;
    if (cur.move) tx = cur.move[0] + (cur.move[1] - cur.move[0]) * (u / cur.dur);
    if (cur.dx) tx += cur.dx * (1 - smooth(u / SETTLE));      // part d'où finissait la pose précédente
    if (cur.fadeIn) op *= smooth(u / cur.fadeIn);
    if (cur.fadeOut) op *= 1 - smooth((u - (cur.dur - cur.fadeOut)) / cur.fadeOut);
    const box = { x: actor.x + tx, y: GROUND - actor.h * 0.975, w: actor.w, h: actor.h };
    const cx = box.x + box.w / 2;
    const fade = clamp01(u / XF), swap = prev.clip !== cur.clip && fade < 1 && !prev.hidden;
    drawShadow(L, cx, cur.rx || 20, op);
    if (swap) {
      const pm = bank.man[prev.clip];
      const pp = clipTime(prev, prev.dur) * pm.fps;
      const pbox = { ...box, x: actor.x + (prev.move ? prev.move[1] : 0) };
      drawClip(L, bank, prev.clip, pp, prev.loop, pbox, prev.flip, Math.min(1, 2 * (1 - fade)));
    }
    drawClip(L, bank, cur.clip, clipTime(cur, u) * bank.man[cur.clip].fps, cur.loop, box, cur.flip,
      op * (swap ? Math.min(1, 2 * fade) : 1));
    return { cur, u, cx, box };
  }

  /* « zZz » du dormeur, au-dessus de sa tête. */
  function drawZzz(L, t, on) {
    if (on <= 0) return;
    const ctx = L.ctx, s = L.k;
    ["z", "z", "Z"].forEach((c, i) => {
      const k = ((((t - i * 1.2) % 3.6) + 3.6) % 3.6) / 3.6;
      const size = [9, 11, 13][i] * (0.6 + 0.5 * k);
      ctx.save();
      ctx.translate((ZX + 10 * k - U0) * s, (ZY - 22 * k) * s);
      ctx.rotate(((-10 + 18 * k) * Math.PI) / 180);
      ctx.globalAlpha = on * (k < 0.2 ? k / 0.2 : 1 - (k - 0.2) / 0.8) * 0.95;
      ctx.font = `italic 700 ${size * s}px "IM Fell English", Georgia, serif`;
      ctx.fillStyle = "#f5e8cf";
      ctx.shadowColor = "rgba(230,184,92,.6)";
      ctx.shadowBlur = 4 * s;
      ctx.fillText(c, 0, 0);
      ctx.restore();
    });
  }

  async function start() {
    const right = document.querySelector(".grove-right"), left = document.querySelector(".grove-left");
    // Résolution adaptée à la taille réelle du nain à l'écran : demi-taille sur téléphone.
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const shownPx = (DRINKER.w / 240) * right.getBoundingClientRect().width * dpr;
    // Comparaison : index.html?fps=48 prend les planches à 48 images par seconde quand elles
    // existent, celles à 24 sinon.
    const set = shownPx < 150 ? "sd" : "hd";
    const getMan = async (d) => (await fetch(`nains/${d}/manifest.json?v=${V}`)).json();
    const man = await getMan(set);
    if (new URLSearchParams(location.search).get("fps") === "48") Object.assign(man, await getMan(set + "48"));

    const cyc = (n) => man[n].n / man[n].fps;
    const F = (n) => n / 24;                              // image n à 24 i/s, en secondes
    // Buveur (une seule aquarelle) : il lève sa chope, boit à longs traits, la redescend
    // et se tapote le ventre, en boucle. Aucun changement de pose, donc aucun fondu.
    const PT = timeline([{ clip: "drink", dur: cyc("drink"), loop: true, rx: 22 }]);
    const STILL = 0.5;                                    // image fixe si animations réduites
    // Dormeur : se redresse sur le coude, se réveille assis, se lève, s'étire,
    // baisse les bras, vacille, retombe assis, pique du nez, s'affale et se rendort.
    // Il quitte l'étirement à l'image 51 (bras qui redescendent) et le hochement à
    // l'image 34 (tête tombée) : ce sont les images les plus proches de la pose suivante.
    // dx : décalage de départ (unités du bosquet) qui raccorde la position de la pose précédente.
    const ST = timeline([
      { clip: "up", dur: cyc("up"), dx: 5, rx: 32 },
      { clip: "wake", dur: cyc("wake"), rx: 26 },
      { clip: "getup", dur: cyc("getup"), dx: -5.5, rx: 19 },
      { clip: "stretch", dur: F(51), rx: 17 },
      { clip: "lower", dur: cyc("lower"), rx: 17 },
      { clip: "sway", dur: cyc("sway"), rx: 19 },
      { clip: "plop", dur: cyc("plop"), dx: 4.8, rx: 27 },
      { clip: "nod", dur: 2 * cyc("nod") + F(34), loop: true, dx: -1.6, rx: 26 },
      { clip: "slump", dur: cyc("slump"), rx: 32 },
      { clip: "lie", dur: 3 * cyc("lie"), loop: true, dx: -5, rx: 36 },
    ]);
    const SOFF = 3;                                       // décalage du dormeur (s)
    const bank = await loadBank(man, ["drink", ...new Set(ST.segs.map((s) => s.clip))]);

    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    let lastT = STILL;
    let ready = false;
    const repaint = () => { if (ready) paint(lastT); };   // le canvas est vidé quand il change de taille
    const R = makeLayer(right, '.shroom[x="8"], .shroom[x="46"]', repaint);
    const Lf = makeLayer(left, '.shroom[x="50"], .shroom[x="152"], .shroom[x="203"]', repaint);
    ready = true;

    function paint(T) {
      lastT = T;
      for (const L of [R, Lf]) L.ctx.clearRect(0, 0, L.cv.width, L.cv.height);
      drawActor(R, bank, DRINKER, PT, T);
      const s = drawActor(Lf, bank, SLEEPER, ST, T + SOFF);
      drawZzz(Lf, s.u, s.cur.clip === "lie" ? clamp01((s.u - 1) / 0.6) * clamp01((s.cur.dur - s.u) / 0.4) : 0);
    }

    paint(lastT);
    document.documentElement.classList.add("nains-aquarelle");   // masque les nains vectoriels

    let t0 = null, raf = 0;
    const frame = (now) => {
      if (t0 === null) t0 = now;
      paint((now - t0) / 1000);
      raf = requestAnimationFrame(frame);
    };
    // Vérification : index.html?nains=12.5 fige la scène à 12,5 s (window.nainsPaint(t) pour changer).
    const fixed = parseFloat(new URLSearchParams(location.search).get("nains"));
    const run = () => {
      cancelAnimationFrame(raf);
      if (!Number.isNaN(fixed)) { paint(fixed); window.nainsPaint = paint; }
      else if (reduce.matches) paint(STILL);
      else { t0 = null; raf = requestAnimationFrame(frame); }
    };
    reduce.addEventListener?.("change", run);
    run();
  }

  // Après l'affichage de la page, quand le navigateur est disponible.
  const later = () => (window.requestIdleCallback || ((f) => setTimeout(f, 200)))(() => {
    start().catch(() => {
      // Échec (réseau, décodage) : on revient aux nains vectoriels.
      document.documentElement.classList.remove("nains-aquarelle");
      document.querySelectorAll(".nains-layer, .nains-front").forEach((n) => n.remove());
      document.querySelectorAll(".nains-behind").forEach((n) => n.classList.remove("nains-behind"));
    });
  }, { timeout: 2000 });
  if (document.readyState === "complete") later();
  else window.addEventListener("load", later, { once: true });
})();
