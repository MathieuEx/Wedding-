# Forêt plus crédible — plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remplacer le décor « dessin animé » par une forêt de nuit crédible (arbres procéduraux, perspective atmosphérique, lumière de lune, grain, personnages en volume) sans toucher au contenu de la carte.

**Architecture:** Site statique (`index.html`, `style.css`, `script.js`). Le décor reste dans `.scene` ; les arbres sont générés en SVG par `script.js`, le ciel étoilé sur un canvas dédié, le grain par un filtre SVG `feTurbulence`. Les symboles `#gnome`, `#amanita`, `#lantern` sont redessinés dans `index.html`.

**Tech Stack:** HTML/CSS/JS natif, SVG, Canvas 2D. Aucune dépendance.

**Spec:** `docs/superpowers/specs/2026-12-05-foret-credible-design.md`

## Global Constraints
- Pas de photo, pas de bitmap, pas de WebGL, pas de dépendance.
- Contenu de la carte, feuilles qui tombent, lucioles, polices et palette (`:root`) inchangés.
- `prefers-reduced-motion` respecté (aucune nouvelle animation sans repli).
- Fonctionne de 320 px de large au desktop, et en paysage (hauteur ≤ 500 px).
- Incrémenter les `?v=` de `style.css` et `script.js` dans `index.html`.

## Vérification (pas de framework de test : site statique)
Servir le dossier : `python3 -m http.server 8080` (via `.claude/launch.json`, preview `site`), puis dans le navigateur intégré :
- console sans erreur ;
- captures desktop (1440×900), mobile (375×812), paysage (812×375) ;
- carte lisible : texte crème/or nettement contrasté sur le décor.

## Review Focus
- Redimensionnement / rotation du téléphone : les arbres et étoiles se régénèrent sans trou ni déformation.
- Téléphone modeste : pas de `filter: blur()` animé sur de grands SVG ; le flou est statique, l'animation reste en `transform`.
- `prefers-reduced-motion` : décor complet mais immobile.
- Petit écran 320 px : les bosquets (nains) ne recouvrent pas la carte.
- Lisibilité de la carte sur le nouveau décor plus contrasté.

---

### Task 1: Ciel — étoiles, voile de nuages, lune, rayons

**Files:**
- Modify: `index.html` (remplacer `<div class="stars">` par `<canvas id="stars">`, ajouter `<div class="clouds">`)
- Modify: `style.css` (`.stars`, `.moon`, `.rays`, nouvelle `.clouds`)
- Modify: `script.js` (nouvelle section « Ciel étoilé »)

**Interfaces:**
- Produces: `drawStars(animate: boolean): void`, redessinée au resize ; rien d'autre n'en dépend.

- [ ] Étoiles : ~`(W*H)/2500` étoiles (max 600) sur la moitié haute, densité décroissante vers l'horizon, rayons 0.3–1.4 px, teintes blanc/crème/bleuté, scintillement individuel (phase/vitesse), quelques étoiles plus brillantes avec halo. Rafraîchi à ~15 fps pour économiser la batterie ; image fixe si reduced motion.
- [ ] Nuages : 2–3 bandes de dégradés radiaux très étirés, opacité ≤ .12, dérive lente en `transform`.
- [ ] Lune : disque avec mers sombres irrégulières (plusieurs radial-gradients), limbe légèrement assombri, halo doux en `box-shadow` statique + un grand halo radial derrière.
- [ ] Rayons : remplacer les bandes nettes par 4–6 faisceaux en `conic-gradient` flous (blur statique), masqués vers le bas.
- [ ] Vérifier (desktop/mobile/paysage, console propre) et committer : `Ciel plus réaliste : étoiles, nuages, lune`.

### Task 2: Arbres procéduraux et perspective atmosphérique

**Files:**
- Modify: `index.html` (4 plans : `.forest-distant`, `.forest-far`, `.forest-mid`, `.forest-near`, brumes intercalées)
- Modify: `style.css` (`.forest-*`, couleurs/flou par plan)
- Modify: `script.js` (`drawForest`, `forests`)

**Interfaces:**
- Consumes: `rand(min, max)`, `svgPath(svg, d)` existants.
- Produces: `drawForest(svg: SVGElement, opts: { count, minH, maxH, conifer: number, rim: boolean }): void` — `conifer` = proportion de sapins (0–1), `rim` = ajoute le liseré de lune.

- [ ] Feuillu : tronc effilé et légèrement courbé, branches récursives (profondeur 3–4, angle ±20–40°, longueur ×0.65–0.8), couronne = 25–60 petites touffes (cercles/ellipses déformés) placées aux extrémités des branches, contour irrégulier.
- [ ] Sapin : axe central, 8–14 étages de branches tombantes en dents de scie, pointe fine, largeur croissante vers le bas avec irrégularités.
- [ ] Liseré de lune (`rim: true`) : second chemin identique décalé de 1.5–3 px vers la gauche/bas, rempli de la couleur du plan, le chemin principal passant en dégradé linéaire éclairé côté droit (lune en haut à droite).
- [ ] Plans (distant → near) : couleurs interpolées de la brume (`#8a4a5a`-ish, clair) vers presque noir (`#140710`) ; flou statique 2.5 / 1.2 / 0.4 / 0 px ; balancement existant conservé uniquement en `transform` sur near et mid.
- [ ] Brume : une couche entre chaque plan, plus dense près du sol.
- [ ] Vérifier que le resize (seuil de 40 px conservé) régénère proprement, puis committer : `Arbres procéduraux et perspective atmosphérique`.

### Task 3: Grain, sol et lumière de lanterne

**Files:**
- Modify: `index.html` (filtre `<filter id="grain">` dans `.defs`, `<div class="grain">`, `<svg class="ground">`)
- Modify: `style.css` (`.grain`, `.ground`)
- Modify: `script.js` (génération du sol)

**Interfaces:**
- Produces: `drawGround(svg: SVGElement): void`, appelée avec `drawForests()`.

- [ ] Grain : couche plein écran `feTurbulence` (baseFrequency ~.9, 2 octaves) en `mix-blend-mode: overlay`, opacité .06–.1, statique.
- [ ] Sol : bande basse (~10 % de hauteur) au profil ondulé, touffes d'herbe/mousse en traits fins, quelques racines et pierres, éclairage plus chaud au centre (lueur orangée existante).
- [ ] Lanterne : flaque de lumière elliptique chaude au sol sous le nain de gauche (radial-gradient, `mix-blend-mode: screen`), pulsation douce existante réutilisée.
- [ ] Vérifier et committer : `Grain, sol et lumière de lanterne`.

### Task 4: Nains et amanites en volume

**Files:**
- Modify: `index.html` (symboles `#gnome`, `#amanita`, `#lantern`, `#flyer`, dégradés associés)
- Modify: `style.css` (`.g-tunic`, `.g-hat` si besoin)

**Interfaces:**
- Consumes: les variables CSS `--tunic`, `--hat`, `--blink` et les classes `.g-eyes`, `.flame`, `.wing` doivent rester utilisables (mêmes `viewBox` : amanita `0 0 60 70`, gnome `0 0 80 130`, lantern `0 0 20 30`, flyer `0 0 130 140`) pour ne pas casser les `<use>` existants.

- [ ] Amanite : chapeau bombé avec dégradé de volume et reflet, verrues en relief (ellipses crème avec ombre), lamelles visibles sous le bord, pied fibreux avec anneau tombant et volve bulbeuse, ombre de contact au sol.
- [ ] Nain : ombrage du bonnet (pli, côté ombre via overlay sombre en dégradé car le fond vient de `--hat`), barbe en mèches, nez et joues modelés, ceinture en cuir, mains et bottes ombrées, ombre portée elliptique.
- [ ] Lanterne : verre ambré, cadre métallique, lueur interne.
- [ ] Vérifier les deux bosquets, le séparateur de la carte, les petites amanites de la carte et les nains volants ; committer : `Nains et amanites redessinés en volume`.

### Task 5: Harmonisation de la carte et finitions

**Files:**
- Modify: `style.css` (`.card`, media queries), `index.html` (`?v=`)

- [ ] Ajuster `--glass` / ombre de la carte seulement si la lisibilité baisse sur le nouveau décor.
- [ ] Vérifier 320 px, 375 px, paysage, desktop, et reduced motion (émuler via DevTools ou `matchMedia`) ; corriger les chevauchements bosquets/carte.
- [ ] Incrémenter les `?v=` et committer : `Harmonise la carte avec le nouveau décor`.
