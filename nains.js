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
  const XF = 0.2;                     // fondu entre deux poses (s)
  const V = "20261205f";              // à changer quand les planches changent (cache du navigateur)
  const PICKER = { x: 70, w: 93.8, h: 128 };
  const SLEEPER = { x: 64, w: 89.3, h: 115 };

  const clamp01 = (v) => Math.min(Math.max(v, 0), 1);
  const smooth = (k) => { k = clamp01(k); return k * k * (3 - 2 * k); };
  const bell = (k) => Math.sin(Math.PI * clamp01(k));

  /* Planches : téléchargées puis décodées hors du fil principal (Blob → ImageBitmap). */
  async function loadBank(man) {
    const entries = await Promise.all(Object.entries(man).map(async ([n, m]) => {
      const r = await fetch(`${m.file}?v=${V}`);
      if (!r.ok) throw new Error(m.file);
      return [n, await createImageBitmap(await r.blob())];
    }));
    return { man, bmp: Object.fromEntries(entries) };
  }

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
    if (cur.fadeIn) op *= smooth(u / cur.fadeIn);
    if (cur.fadeOut) op *= 1 - smooth((u - (cur.dur - cur.fadeOut)) / cur.fadeOut);
    const box = { x: actor.x + tx, y: GROUND - actor.h * 0.975, w: actor.w, h: actor.h };
    const cx = box.x + box.w / 2;
    const fade = clamp01(u / XF), swap = prev.clip !== cur.clip && fade < 1 && !prev.hidden;
    drawShadow(L, cx, cur.rx || 20, op);
    if (swap) {
      const pm = bank.man[prev.clip];
      const pp = prev.loop ? prev.dur * pm.fps : pm.n - 1;
      const pbox = { ...box, x: actor.x + (prev.move ? prev.move[1] : 0) };
      drawClip(L, bank, prev.clip, pp, prev.loop, pbox, prev.flip, Math.min(1, 2 * (1 - fade)));
    }
    drawClip(L, bank, cur.clip, u * bank.man[cur.clip].fps, cur.loop, box, cur.flip,
      op * (swap ? Math.min(1, 2 * fade) : 1));
    return { cur, u, cx };
  }

  /* Le champignon à cueillir, posé au sol tant que le nain ne l'a pas pris
     (dans la pose à genoux, il fait partie des images : il monte avec la main). */
  function drawGroundShroom(L, bank, tl, T) {
    const { cur, u } = segAt(tl, T);
    let a = 0;
    if (cur.hidden) a = smooth(u / cur.dur);                     // il repousse pendant que le nain est parti
    else if (cur.clip === "walk" || cur.clip === "reach" || cur.clip === "crouch") a = 1;
    else if (cur.clip === "pick" && u < XF) a = 1;               // pendant le fondu vers la pose à genoux
    const box = { x: PICKER.x, y: GROUND - PICKER.h * 0.975, w: PICKER.w, h: PICKER.h };
    drawClip(L, bank, "shroom", 0, false, box, false, a);
  }

  /* Paillettes dorées autour du champignon cueilli. */
  function drawSparkles(L, x, y, k) {
    if (k <= 0 || k >= 1) return;
    const ctx = L.ctx, s = L.k;
    for (let i = 0; i < 9; i++) {
      const a = -Math.PI / 2 + (i - 4) * 0.32, r = (7 + (i * 37 % 9)) * smooth(k);
      ctx.globalAlpha = bell(k) * 0.95;
      ctx.fillStyle = i % 2 ? "#ffe2a0" : "#e6b85c";
      ctx.beginPath();
      ctx.arc((x + Math.cos(a) * r - U0) * s, (y + Math.sin(a) * r - 4 * k) * s,
        (0.7 + (i % 3) * 0.35) * s, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  /* « zZz » du dormeur. */
  function drawZzz(L, t, on) {
    if (on <= 0) return;
    const ctx = L.ctx, s = L.k;
    ["z", "z", "Z"].forEach((c, i) => {
      const k = ((((t - i * 1.2) % 3.6) + 3.6) % 3.6) / 3.6;
      const size = [9, 11, 13][i] * (0.6 + 0.5 * k);
      ctx.save();
      ctx.translate((84 + 10 * k - U0) * s, (104 - 22 * k) * s);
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
    const shownPx = (PICKER.w / 240) * right.getBoundingClientRect().width * dpr;
    const set = shownPx < 150 ? "sd" : "hd";
    const man = await (await fetch(`nains/${set}/manifest.json?v=${V}`)).json();
    const bank = await loadBank(man);

    const cyc = (n) => man[n].n / man[n].fps;
    const STRIDE = 25;                                    // unités parcourues par cycle de marche (2 pas)
    // Cueilleur : arrive devant un champignon, se penche, s'accroupit, s'agenouille,
    // le cueille, se relève, le montre et repart en le tenant.
    const D = 6;                                          // décalage de la marche sur les poses suivantes
    const PT = timeline([
      { clip: "walk", dur: 3 * cyc("walk"), loop: true, move: [-3 * STRIDE - D, -D], fadeIn: 1, rx: 16 },
      { clip: "reach", dur: cyc("reach"), rx: 17 },
      { clip: "crouch", dur: cyc("crouch"), rx: 19 },
      { clip: "pick", dur: cyc("pick"), rx: 27 },
      { clip: "rise", dur: cyc("rise"), rx: 20 },
      { clip: "show", dur: cyc("show"), rx: 17 },
      { clip: "walkM", dur: 3 * cyc("walk"), loop: true, flip: true, move: [2, 2 - 3 * STRIDE], fadeOut: 1.2, rx: 16 },
      { clip: "walk", dur: 1.5, loop: true, hidden: true },          // en coulisse ; le champignon repousse
    ]);
    const SHOW = PT.segs.find((s) => s.clip === "show");
    // Dormeur : se redresse sur le coude, se réveille assis, se lève, s'étire,
    // baisse les bras, vacille, retombe assis, pique du nez, s'affale et se rendort.
    const ST = timeline([
      { clip: "up", dur: cyc("up"), rx: 32 },
      { clip: "wake", dur: cyc("wake"), rx: 26 },
      { clip: "getup", dur: cyc("getup"), rx: 19 },
      { clip: "stretch", dur: cyc("stretch"), rx: 17 },
      { clip: "lower", dur: cyc("lower"), rx: 17 },
      { clip: "sway", dur: cyc("sway"), rx: 19 },
      { clip: "plop", dur: cyc("plop"), rx: 27 },
      { clip: "nod", dur: 2 * cyc("nod"), loop: true, rx: 26 },
      { clip: "slump", dur: cyc("slump"), rx: 32 },
      { clip: "lie", dur: 3 * cyc("lie"), loop: true, rx: 36 },
    ]);
    const SOFF = 3;                                       // décalage du dormeur (s)

    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    let lastT = SHOW.start + 2;                           // image fixe si animations réduites
    let ready = false;
    const repaint = () => { if (ready) paint(lastT); };   // le canvas est vidé quand il change de taille
    const R = makeLayer(right, '.shroom[x="8"], .shroom[x="46"]', repaint);
    const Lf = makeLayer(left, '.shroom[x="50"], .shroom[x="152"], .shroom[x="203"]', repaint);
    ready = true;

    function paint(T) {
      lastT = T;
      for (const L of [R, Lf]) L.ctx.clearRect(0, 0, L.cv.width, L.cv.height);
      drawGroundShroom(R, bank, PT, T);
      const p = drawActor(R, bank, PICKER, PT, T);
      drawSparkles(R, p.cx + 31, 128, p.cur.clip === "pick" ? (p.u - 1.5) / 0.9 : 0);   // il sort de terre
      drawSparkles(R, p.cx + 23, 95, p.cur.clip === "show" ? (p.u - 0.8) / 0.9 : 0);    // il le montre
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
      else if (reduce.matches) paint(SHOW.start + 2);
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
