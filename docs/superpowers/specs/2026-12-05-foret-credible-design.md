# Forêt plus crédible — design

## Intention
Le save-the-date garde son univers de conte (forêt de nuit automnale, nains,
amanites, lune, lucioles, feuilles qui tombent), mais le décor doit quitter le
rendu « dessin animé » pour une illustration crédible : profondeur, lumière et
matière. Les invités doivent avoir l'impression de regarder une vraie forêt
enchantée, pas des formes géométriques.

## Objectifs
- Arbres aux silhouettes naturelles (troncs, branches, feuillage irrégulier).
- Perspective atmosphérique : plans lointains plus clairs, plus flous, noyés dans la brume.
- Lumière cohérente : la lune éclaire depuis le haut à droite (liseré sur les
  silhouettes, rayons dans la brume) ; la lanterne éclaire le sol autour du nain.
- Matière : grain léger (écorce, sol, ciel) au lieu d'aplats.
- Nains et amanites redessinés avec volumes, ombres portées, proportions plus naturelles.
- Ciel plus nocturne et naturel (étoiles nombreuses et variées, voile de nuages).

## Non-objectifs
- Pas de photo, pas d'images bitmap, pas de WebGL, pas de dépendance.
- Le contenu de la carte (prénoms, date, lieu, compte à rebours, boutons,
  mentions légales) ne change pas.
- Les feuilles qui tombent (déjà réalistes) restent telles quelles.

## Anti-objectifs (échec même si « ça marche »)
- Site lent ou saccadé sur un téléphone moyen.
- Décor qui gêne la lecture de la carte.
- Perdre le côté féerique et chaleureux (palette prune / terracotta / or).

## Contraintes
- HTML/CSS/JS statique, polices auto-hébergées, déploiement inchangé.
- Respect de `prefers-reduced-motion`, petits téléphones et paysage.

## Approches envisagées
- **A. Redessin procédural en SVG/CSS/canvas (retenue)** : léger, animé, sans droits d'image ; rendu « illustration soignée ».
- B. Photo de forêt en fond : plus réaliste mais incompatible avec les nains dessinés, plus lourd, droits d'image.
- C. Forêt 3D WebGL : spectaculaire mais disproportionné et fragile sur mobile.

## Design (A)
1. **Arbres procéduraux** (`script.js`, `drawForest`) : chaque arbre est généré
   récursivement (tronc effilé, branches qui se divisent) ; les feuillus reçoivent
   une couronne faite de nombreuses touffes irrégulières, les sapins des étages
   dentelés et tombants. Trois à quatre plans, couleur et flou interpolés vers
   la couleur de la brume selon la distance.
2. **Liseré de lune** : chaque plan a une seconde couche décalée/éclairée côté
   lune (dégradé), pour donner du volume aux silhouettes.
3. **Texture** : filtre SVG `feTurbulence` appliqué en surimpression (grain fin,
   faible opacité) sur la scène ; sol avec mousse/racines au premier plan.
4. **Brume et lumière** : brume en plusieurs couches entre les plans, rayons de
   lune plus doux (dégradés coniques flous plutôt que bandes nettes), halo de lune
   plus naturel avec texture de cratères.
5. **Ciel** : étoiles générées (centaines, tailles et intensités variées,
   scintillement individuel) sur canvas ou CSS, voile de nuages translucide.
6. **Nains et amanites** : symboles SVG redessinés avec dégradés de volume,
   ombre portée au sol, plis du bonnet, barbe texturée ; amanites avec chapeau
   bombé, verrues en relief, lamelles sous le chapeau, anneau et volve.
   La lanterne projette une flaque de lumière chaude sur le sol.
7. **Carte** : ajustements légers seulement (verre un peu plus sombre si
   nécessaire pour la lisibilité sur le nouveau décor).

## Laissé au constructeur
Nombre exact d'arbres par plan, valeurs de flou/couleur, détails du dessin des
personnages, à régler visuellement dans le navigateur (desktop, mobile, paysage).
