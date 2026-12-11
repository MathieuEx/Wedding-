/* Fée aquarelle (pantin 2D animé dans Blender, voir outils/nains/).

   Elle prend la place du premier petit volant du ciel et garde son trajet (traversée,
   dérive, flottement : animations CSS de .flyer). Dans son canvas :
   - les deux ailes, peintes à part, battent en temps réel autour de leur attache ;
   - le corps est une boucle de 2 s rendue dans Blender (tête, bras, jambes, lanterne) ;
   - la lanterne diffuse un halo qui vacille.
   Le petit volant vectoriel reste affiché tant que tout n'est pas chargé, et en cas d'échec. */
(() => {
  "use strict";
  const flyer = document.querySelector(".flyer");
  if (!flyer || !("createImageBitmap" in window)) return;

  const V = "20261211a";               // à changer quand les images changent (cache du navigateur)
  const W = 80;                         // largeur affichée (px CSS)
  // Repère : une image du corps = 474 × 720 unités (pose de 394 × 640 + marge de 40).
  const FW = 474, FH = 720;
  const WING = { top: 130, h: 231, pivot: 0.63, left: 247, right: 227 };   // attaches dans le dos
  const LANTERN = { x: 398, y: 384, len: 51 };                             // anneau, longueur de la chaîne
  const FLAP = 0.3;                     // durée d'un battement d'ailes (s)

  async function bitmap(url) {
    const r = await fetch(`${url}?v=${V}`);
    if (!r.ok) throw new Error(url);
    return createImageBitmap(await r.blob());
  }

  async function start() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const set = W * dpr > 110 ? "hd" : "sd";
    const dir = `nains/fee/${set}`;
    const m = (await (await fetch(`${dir}/manifest.json?v=${V}`)).json()).fly;
    const [sheet, wingL, wingR] = await Promise.all([bitmap(m.file), bitmap(`${dir}/aile-g.webp`), bitmap(`${dir}/aile-d.webp`)]);

    const cv = document.createElement("canvas");
    cv.className = "fee";
    cv.setAttribute("aria-hidden", "true");
    cv.width = Math.round(W * dpr);
    cv.height = Math.round((W * dpr * FH) / FW);
    const ctx = cv.getContext("2d");
    const k = cv.width / FW;
    const cols = m.cols || m.n, loop = m.n / m.fps;

    function wing(img, x, side, close) {
      const h = WING.h * k, w = (h * img.width) / img.height;
      ctx.save();
      ctx.translate(x * k, (WING.top + WING.h * WING.pivot) * k);
      ctx.rotate((side * 7 * close * Math.PI) / 180);
      ctx.scale(1 - 0.72 * close, 1);
      ctx.globalAlpha = 0.92 - 0.2 * close;
      ctx.drawImage(img, side < 0 ? -w : 0, -WING.pivot * h, w, h);
      ctx.restore();
    }

    function frame(n, alpha) {
      ctx.globalAlpha = alpha;
      ctx.drawImage(sheet, (n % cols) * m.fw, Math.floor(n / cols) * m.fh, m.fw, m.fh, 0, 0, cv.width, cv.height);
    }

    function paint(t) {
      ctx.clearRect(0, 0, cv.width, cv.height);
      // Ailes derrière le corps : ouvertes, elles se replient vite puis se rouvrent.
      const close = Math.pow(0.5 - 0.5 * Math.cos((2 * Math.PI * t) / FLAP), 1.4);
      wing(wingL, WING.left, -1, close);
      wing(wingR, WING.right, 1, close);
      // Corps : image de la boucle, fondue avec la suivante.
      const p = (((t * m.fps) % m.n) + m.n) % m.n, i = Math.floor(p), f = p - i;
      frame(i, 1);
      if (f > 0.5) frame((i + 1) % m.n, 2 * (f - 0.5));
      ctx.globalAlpha = 1;
      // Halo de la lanterne, qui suit à peu près son balancement (±7°) et vacille.
      const a = (7 * Math.cos((2 * Math.PI * t) / loop) * Math.PI) / 180;
      const lx = (LANTERN.x - LANTERN.len * Math.sin(a)) * k, ly = (LANTERN.y + LANTERN.len * Math.cos(a)) * k;
      const flick = 0.82 + 0.1 * Math.sin(t * 11.3) + 0.08 * Math.sin(t * 6.7);
      const g = ctx.createRadialGradient(lx, ly, 0, lx, ly, 46 * k * flick);
      g.addColorStop(0, "rgba(255,214,140,.55)");
      g.addColorStop(0.35, "rgba(255,180,90,.22)");
      g.addColorStop(1, "rgba(255,160,70,0)");
      ctx.globalCompositeOperation = "lighter";
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, cv.width, cv.height);
      ctx.globalCompositeOperation = "source-over";
    }

    paint(0.15);
    flyer.style.setProperty("--w", `${W}px`);
    flyer.querySelector(".flyer-bob svg").replaceWith(cv);

    // Vérification : index.html?fee=0.4 fige la fée à 0,4 s (window.feePaint(t) pour changer).
    const fixed = parseFloat(new URLSearchParams(location.search).get("fee"));
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    let raf = 0, t0 = null;
    const tick = (now) => {
      if (t0 === null) t0 = now;
      paint((now - t0) / 1000);
      raf = requestAnimationFrame(tick);
    };
    const run = () => {
      cancelAnimationFrame(raf);
      if (!Number.isNaN(fixed)) { paint(fixed); window.feePaint = paint; }
      else if (reduce.matches) paint(0.15);
      else { t0 = null; raf = requestAnimationFrame(tick); }
    };
    reduce.addEventListener?.("change", run);
    run();
  }

  // Après l'affichage de la page, quand le navigateur est disponible.
  const later = () => (window.requestIdleCallback || ((f) => setTimeout(f, 200)))(() => {
    start().catch(() => {});            // échec : le petit volant vectoriel reste
  }, { timeout: 2000 });
  if (document.readyState === "complete") later();
  else window.addEventListener("load", later, { once: true });
})();
