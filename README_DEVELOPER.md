# QuickerBridge — guide développeur

Version 1.09 · Anthony Chéruel · 2026-12-26

## Quel fichier utiliser ou envoyer ?

Le fichier **QuickerBridge-v<version>-<date>.html** suffit pour utiliser l’outil ou
l’envoyer, avec une connexion Internet au premier démarrage. Il est joint à chaque
[release GitHub](https://github.com/acheruel/QuickerBridge/releases), avec l’archive
`portable.zip` (guides, exemples et notices) et l’archive des sources.

## Publier une version

1. Changez `quickerbridge/version.py` et ajoutez la section « What’s new in <version> »
   de `CHANGELOG.md` : elle devient le texte de la release.
2. Ouvrez une pull request. Le workflow `ci.yml` construit les fichiers, puis lance les
   tests natifs, les tests dans la configuration du navigateur et l’essai de la page dans
   Chromium. Le contrôle `test` résume le tout.
3. Fusionnez dans `main`. Si tout passe encore, le site GitHub Pages est publié et la
   release `v<version>` est créée. Si un test échoue, l’ancien site reste en ligne.

Les fichiers générés ne sont plus dans git (v1.09) : le HTML autonome,
`QuickerBridge.cmd`, `release/` et, dans `dist/`, `solver-bundle.js`, `examples.js`,
`default-result.js`, `version.js` et `QuickerBridge-source.zip`.

## Architecture et fichiers à modifier

| Fichier | Responsabilité |
| --- | --- |
| `dist/index.html` | Page; charge `css/*.css` puis les scripts dans l’ordre de `STYLES` / `SCRIPTS` de `build_portable.py` (v1.01) |
| `dist/js/i18n.js` | Textes FR/EN : table de base puis ajouts de chaque version |
| `dist/js/core.js` | Saisie des nombres (style QuickerUnits), fenêtres flottantes, menus, accessibilité |
| `dist/js/project.js` | Projet JSON, exemples, réinitialisation, annuler/rétablir, sauvegarde auto, Excel |
| `dist/js/inputs.js` | Panneau de gauche : champs, véhicule, appuis, piétons, déformation imposée, coupure |
| `dist/js/section-ui.js` | Cartes de section, inertie, poids propre, tableau des zones par travée (v1.01) |
| `dist/js/beam.js` | Croquis de la poutre (aligné sur les diagrammes, `beamX`) et encart de section |
| `dist/js/charts.js` | Diagrammes V, M, δ, réactions, EI : géométrie, étiquettes, survol |
| `dist/js/influence.js` | Lignes d’influence et animation du passage du camion |
| `dist/js/results.js` | Calcul, vues de résultats, tableau des stations, démarrage |
| `dist/js/boot.js`, `dist/js/extensions.js` | État global et branchement des événements (exécutés dans cet ordre, après les fichiers de fonctions) |
| `dist/css/*.css` | Styles dans l’ordre de la cascade : base, composants, fonctions v0.9–0.9.7, finitions, résistance, mise en page |
| `dist/browser-solver.js` | Worker Pyodide, chargement et échanges JSON |
| `quickerbridge/models.py` | Entrées validées et valeurs initiales |
| `quickerbridge/sections.py` | I acier, rapport d’inertie M (poutre seule, 3n, 1n, I′), zones de hauteur, EI |
| `quickerbridge/engine.py` | Influences, groupes d’essieux, enveloppes, cache |
| `quickerbridge/loads.py` | Véhicules, facteurs, charge de voie et charges permanentes |
| `quickerbridge/thermal.py` | Courbure thermique indépendante |
| `quickerbridge/modal.py` | Modes propres (v0.8) : fréquences, périodes, formes, masse modale |
| `dist/modes.js` | Vue « Modes propres » : animation, spectre, six modes et temps réel par défaut |
| `dist/comparison.js` | Comparaison de deux JSON, enveloppes et extrema sans remplacer le projet courant |
| `quickerbridge/distribution.py` | v0.9 : fraction de charge de camion FT S6-25, pont à dalle sur poutres (tableaux 3.5, 3.6, 5.3 à 5.7, figures 5.1 et 5.2); v1.01 : tabliers en grille d’acier, aluminium et bois sur poutres d’acier (5.6.7, tableaux 5.8 à 5.12, A5.3.4, A5.3.5, règle du levier) |
| `quickerbridge/section_props.py` | v0.9.3bis : propriétés de section acier seul, mixte 3n et 1n, effectives (affichage seulement) |
| `quickerbridge/resistance.py` | v0.9.97–0.9.98 : résistance pondérée des poutres assemblées en acier, S6-25 chap. 10, à chaque station (`resistance_all`) : classes, Mr+ et Mr− mixtes ou acier seul (déversement, Frd), Vr, interaction V-M; affichage seulement. v1.07 : âme et quatre cornières (`Section.built_up`), panneaux d’extrémité (`end_panel`). v1.05 : classe 3 des semelles 250/√Fy (tableau 10.3), aucun M− si toutes les travées sont simples (`simply_supported`), ω2 calculé par segment non retenu sur demande (`Resistance.omega2_auto`, `unbraced_segments`) |
| `dist/resistance.js` | v1.08 : diagrammes efforts et résistance en tête de l’onglet (`resMini`) et de la note (`resPlot`). v1.07 : note en quatre parties repliables, réglages a, L, ω2 dans la fenêtre, justification des cas et formules KaTeX. v0.9.99 : onglet « Résistance » (type par section, âme et déversement, D/C et note en bas); note de calcul flottante avec diagrammes V et M, Vr/Mr, choix permanentes / surcharge / les deux (`resistance.effects`), tableaux une valeur par ligne. v0.9.98 : ne calcul flottante avec ruban D/C |
| `quickerbridge/evaluation.py` | v1.09 : facteur F de capacité portante (S6, 14.15.2.1) à chaque station, en moment, en cisaillement et combinés (`evaluation_all`); U du tableau 14.10 (`moment_u`, `shear_u`) ou imposé (`Resistance.u_moment`, `u_shear`) |
| `dist/evaluation.js`, `dist/css/evaluation.css` | v1.09 : fenêtre « Évaluation » : F le long du pont, choix de U, termes de F à la station |
| `dist/sections.js` | v0.9.3bis : fenêtre « Propriétés de section », créée à la première ouverture |
| `dist/axle.js` | v0.9 : carte FT (onglet Charges), vue « FT · S6-25 », application au facteur d’essieu ou de charge |
| `quickerbridge/section_mesh.py` | v1.06 : maillage triangulaire d’une section dessinée (Delaunay contraint, raffinement de Ruppert, prédicats exacts en entiers), pièces superposées et vides; Python seul |
| `quickerbridge/drawn_section.py` | v1.06 : propriétés d’une section dessinée par éléments finis (formulation de sectionproperties, Tri6, NumPy seul) : J, Cw, centre de torsion, aires de cisaillement, β, modules plastiques, sections multi-matériaux |
| `dist/designer-geometry.js` | v1.06 : contours des pièces, exemples prêts, séparation en plaques et cornières; sans interface, lu aussi par les tests avec Node |
| `dist/designer.js`, `dist/css/designer.css` | v1.06 : fenêtre « Section quelconque » (onglet Sections) : dessin, pièces, résultats, ajout aux sections du pont |
| `dist/vendor/katex/` | v1.07 : KaTeX (MIT), formules de la note de résistance; `katex.css` contient les polices en data URI pour que le HTML reste autonome |
| `quickerbridge/browser.py` | Actions du worker, une fonction par action (`ACTIONS`) |
| `quickerbridge/projects.py` | Schéma de projet et compatibilité |
| `quickerbridge/presets.py` | v0.9.8 : exemples du menu « Exemples » (écrits par le build dans `dist/examples.js` et `examples/`) |
| `quickerbridge/version.py` | Version, date, auteur |
| `vendor/pycba/src/pycba/` | Solveur PyCBA et modifications locales |
| `tests/` | Vérifications classées par sujet : analyse, surcharges, FT, sections, résistance, thermique, modes, exports, projets, application, section dessinée, évaluation; `tests/browser/smoke.cjs` ouvre la page dans Chromium |
| `build_portable.py` | Génération des HTML, bundles et archives |

Ne modifiez pas à la main `solver-bundle.js`, `examples.js`, `version.js` ou `QuickerBridge-v<version>-<date>.html`.
Ils sont régénérés. Le ZIP de sources intégré au worker inclut la licence PyCBA.
Le répertoire `release/` est un livrable, pas une source de travail.

**Une fonction, une définition (v1.09).** Un module ne remplace pas la fonction d’un
autre fichier : il s’abonne à un événement avec `qbOn('results', fn)` (`dist/js/core.js`
en donne la liste), et la fonction l’émet une fois terminée avec `qbEmit`. Un test le
vérifie. Les scripts restent des scripts classiques, dans l’ordre de `SCRIPTS`, pour que
le HTML autonome s’ouvre par un double-clic : un navigateur refuse les modules
JavaScript d’un fichier local.

## Installer et reconstruire

Dans une copie propre du dépôt, Python 3.13 est utilisé par CI :

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m pytest tests -q
.venv/Scripts/python.exe -m black --check quickerbridge tests build_portable.py launch.py
.venv/Scripts/python.exe build_portable.py
```

Sous Linux, utilisez `.venv/bin/python`. Le build seul utilise la bibliothèque
standard de Python; les dépendances scientifiques sont nécessaires aux tests.
`--no-release` régénère le HTML et les assets sans créer les archives de livraison.
Le dossier `release/` est remplacé par chaque build complet; archivez-y toute ancienne
version à conserver avant de reconstruire.

**Quand ajouter un test.** Un test reste s’il compare à une référence indépendante
(formule fermée, feuille de calcul de l’auteur, tableau de la norme, PyCBA,
sectionproperties), s’il reproduit un défaut réellement corrigé, s’il ouvre un ancien
projet, ou s’il est le seul à vérifier une fonction. Ajoutez-le au fichier de son sujet,
pas à un fichier par version. Le poids propre automatique est coupé par défaut dans
les tests; le marqueur `@pytest.mark.self_weight` le garde.

L’essai dans le navigateur demande Node :

```powershell
npm install --no-save playwright
npx playwright install chromium
node tests/browser/smoke.cjs
```

Pour prévisualiser les fichiers séparés pendant le développement seulement :
`python -m http.server 8766 --bind 127.0.0.1 --directory dist`.
Cela n’est pas requis pour utiliser ou partager le HTML autonome.

## Calculs et performance

Voir [NONPRISMATIC.md](NONPRISMATIC.md) pour les formules et la distinction
entre profondeur géométrique et interpolation EI de CSI.

- Les valeurs affichées de I sont brutes; EI inclut M = I config / I poutre (v0.9.99 : jamais saisi, sauf ancien projet « manual »).
- v0.9.99 : `engine.Structure` construit les membrures et nœuds PyCBA. Sans joint, une membrure par travée (comme avant). Rotule : nœud libre, membrure de gauche relâchée. Coupure : lien rotulé-rotulé de `JOINT_LINK` m (rigidité nulle) entre deux nœuds libres. Tronçon retiré : nœuds encastrés, aucune charge (`Structure.active`, `clip`). Les splines d’influence sont par membrure; V et M restent obtenus par l’équilibre des réactions d’appuis.
- v1.09 : l’enveloppe brute du véhicule (αL = 1, sans facteur d’essieu ni FT) reste en mémoire (`engine.live_envelope`, quatre dernières). Un changement de αL, du facteur d’essieu, de FT ou d’une charge permanente ne refait pas le passage du véhicule. La CMD ne s’applique qu’aux essieux : la changer refait le calcul.
- Les caches de rigidité appartiennent à un seul Basis immuable. Ne modifiez pas
  sa structure après création. Le cache des forces fixes est vidé par
  `Basis.solve_loads()` à chaque changement de charges; utilisez cette méthode.
- Le lookup vectorisé EI préserve les mêmes morceaux linéaires et les côtés des sauts.
- La modification locale de `beam.py` remplace les 2001 points Simpson par morceau
  pour les forces fixes par une quadrature de Gauss, avec coupures aux changements
  EI et aux discontinuités de charge. Les ordres 16, 32, 64, 128 sont comparés;
  `quad_vec` intervient si nécessaire. Les autres chemins PyCBA restent inchangés.
- Les influences utilisent 48/96 intervalles par travée plus les points EI;
  EI a 33/65 points par zone variable; la flèche utilise 480/960 points.
- Le passage du véhicule utilise un `linspace` symétrique dont l’espacement maximal
  est 0,25/0,10 m; les deux sens ont ainsi des grilles miroir exactes.
- Le calcul routier reste une enveloppe numérique discrète. Ne confondez pas
  résolution du tableau, influence, intégration et pas de déplacement du camion.
- CL-625 et CL-750-QC vérifient les sous-ensembles d’essieux prescrits. HL-93
  vérifie le camion ou tandem complet et enveloppe l’espacement arrière du camion
  de 4,3 à 9,0 m; sa majoration de 33 % vise les essieux, pas la charge uniforme.
  Cooper emploie le train E complet et sa charge uniforme associée dans PyCBA.
  v0.9.96 : la charge uniforme associée est placée effet par effet
  (`live.lane_extent`, S6 C3.8.4.1) : `spans` (défaut) charge les travées dont
  la réponse unitaire a le bon signe (`Basis.span_units`), `influence` les
  parties de ligne d’influence de ce signe (`Basis.influence_areas`,
  `lane_pieces`), `full` tout le pont (≤ 0.9.95). Par superposition, ce
  placement est indépendant de la position du camion (`lane_envelope`).
  Charge piétonnière (`live.source = "pedestrian"`, `Model.pedestrian`) :
  `pedestrian_envelope` évalue les 2^n − 1 combinaisons de travées (p dépend de
  s); le véhicule d’entretien optionnel (`vehicle_model`) est enveloppé, jamais
  additionné; ni FT ni facteur d’essieu (`distribution.applied`,
  `displayed_axle_factor`). Schéma de projet 13.
  v0.9.97 : `lane_extent` n’est plus proposé dans l’interface (toujours
  `spans`; le moteur garde `influence` et `full` pour les tests et l’API).
  Piétons : p = 4,25 (0,5 + √(5/s)) ≤ 4,25 kPa (`pedestrian_intensity`).
  Niveaux d’évaluation S6-25 chap. 14 (`live.evaluation`, `live.road_class`,
  `loads.evaluation_vehicle`) : CLi-W, W = 625 ou 750 kN, charge de voie
  80 % + q (9/8/7 kN/m); la fraction MTQ automatique est alors inactive.
  `Model.resistance` (onglet Résistance) est exclu de `structure_key`, comme
  `pedestrian`. Schéma de projet 14 (retire a, b, p min, p max).
  v0.9.98 : niveaux d’évaluation pour le CL-625 seulement; classes de route
  `A`, `B`, `CD`. `Model.resistance` : `enabled`, `types` (par indice de
  section), `stiffened`, `stiffener_spacing`, `unbraced_length`; action du
  worker `resistance` avec `job` (toutes les stations, ou `index` pour la note).
  `sections.section_source` donne l’indice de la section qui fournit les
  plaques. Schéma de projet 15.
  Le véhicule d’entretien 24 + 56 kN à 2,0 m n’a ni charge de voie ni CMD.

`python tests/performance.py` mesure un modèle défini de deux travées avec quatre
zones paraboliques. `--baseline chemin/ancienne/source` permet une comparaison
native du wrapper précédent. Les temps ne comprennent pas le téléchargement du
runtime. Les mesures navigateur dépendent du matériel, du cache et du réseau.

## Projets et version

Le schéma 2 utilise la variation de hauteur seule. Les fichiers schéma 1 dont la
signification est identique sont acceptés. Les tapers anciens qui interpolaient
les tôles ou E sont refusés avec explication, afin d’éviter une modification
silencieuse du modèle. La valeur M et les nouveaux facteurs de charge valent 1 par
défaut pour les projets qui les omettent. Le schéma 6 (v0.9) ajoute le bloc `distribution` (FT S6-25); le schéma 7 (v0.9.1)
y ajoute `apply` et retire `effect`. Appliqué, FT multiplie les effets
de la surcharge par zone (`engine.live_scale`, `distribution.station_factors`). Le bloc n’entre pas dans la clé du cache
de la base d’influence. Le schéma 5 (v0.8.6) ajoute `self_weight`
et `spans[].simple`; un projet de schéma ≤ 4 est rouvert avec `self_weight.apply = false`
pour conserver ses résultats. Les travées isostatiques passent par les types
d’éléments PyCBA (`engine.end_releases`); voir `pycba-pinned-pinned-shear.patch`.
v1.08 : le facteur d’essieu manuel suit la même règle que FT (`engine.live_scale`) : il
multiplie tout l’effet de la surcharge, charge de voie comprise; les charges d’essieux
affichées restent physiques.
Incrémentez la version dans `version.py`, mettez à jour la date et reconstruisez.

Avant livraison : exécutez les tests pertinents, vérifiez FR/EN, les deux limites
SVG, les charges nominales — ou réduites par la fraction de voie canadienne — sans
CMD affiché, un changement de zone et un projet rouvert. L’export
Excel a déjà été validé par Anthony; ne redemandez pas ce contrôle de téléchargement.
Voir [VALIDATION.md](VALIDATION.md) pour les preuves et limites de cette livraison.

## Composants tiers

PyCBA est distribué avec sa licence AGPL-3.0-or-later et ses sources. Les changements
locaux incluent CL-750QC et l’intégration non prismatique accélérée. Conservez les
notices et l’archive de sources distribuée avec le site. Le code
original de QuickerBridge est sous licence GPL-3.0-or-later (`LICENSE`), compatible avec
l’AGPL de PyCBA (article 13 des deux licences).
[Notices](THIRD_PARTY_NOTICES.md).
