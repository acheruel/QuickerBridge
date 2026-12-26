# QuickerBridge

Preliminary analysis of continuous bridge girders: moving-load envelopes, influence
lines, vibration modes and the CSA S6-25 truck load fraction FT, for girders of up to
7 spans. It runs in the browser; there is nothing to install.

**Open the app: https://acheruel.github.io/QuickerBridge/**

![QuickerBridge, envelopes of a two-span steel girder under CL-750-QC](docs/screenshots/envelopes.png)

*Version 1.09 · 2026-12-26 · Anthony Chéruel · [Version history](CHANGELOG.md)*

## Scope

- **Live loads:** CL-625, CL-750-QC (MTQ), AASHTO HL-93, Cooper E, maintenance or custom
  vehicles, S6 dynamic allowance, lane loads, pedestrian load. Clicking an extreme shows
  the load arrangement that produces it.
- **Structure:** pinned, roller, integral (fixed) or spring supports, simple spans, split
  piers, deck cut; steel plate girders, riveted girders (web and four angles), NEBT
  precast girders or direct EI, composite
  inertia, non-prismatic haunches.
- **Evaluation of existing bridges:** live load capacity factor F along the bridge in
  moment and in shear (CSA S6, 14.15), with the resistance adjustment factor U of
  Table 14.10 or an imposed value.
- **Section designer:** any drawn cross-section (plates, angles, profiles, polygons,
  holes, several materials, slab on girders): A, I, S, Z, J, Cw, centroid, shear centre,
  shear areas, β. Girders go to the bridge ready for the resistance checks.
- **Results:** V, M, deflection, reactions and EI diagrams, influence lines, vibration
  modes, imposed deformations, staged stresses, steel resistance (S6-25 Section 10),
  S6-25 FT (slab on girders, slabs, steel grid, aluminum and wood decks), Excel workbook
  (FR/EN), `.quickerbridge.json` projects and comparison of two projects.

![Section designer: slab on four girders](docs/screenshots/section-designer.png)

![Resistance sheet of a riveted girder (S6-25 Section 10)](docs/screenshots/resistance-sheet.png)

![Evaluation: factor F along the bridge (CSA S6 Section 14)](docs/screenshots/evaluation.png)

## Use

- **Web:** open the link above in a recent Chrome, Edge or Firefox.
- **Offline:** download `QuickerBridge-v<version>-<date>.html` from the
  [latest release](https://github.com/acheruel/QuickerBridge/releases/latest) and open it. An Internet connection is needed the first time, to download
  the calculation engine.

> **Indicative preliminary values only; not a substitute for detailed design.**
> Linear-elastic 1D beam, one traffic lane, longitudinal effects only. The author cannot
> be held liable for the results.

Validation: [VALIDATION.md](VALIDATION.md) · [NONPRISMATIC.md](NONPRISMATIC.md) ·
Development: [README_DEVELOPER.md](README_DEVELOPER.md)

## Credits and licence

QuickerBridge is free software, © 2026 Anthony Chéruel, under the
[GPL-3.0-or-later](LICENSE).

The beam solver is [PyCBA](https://github.com/ccaprani/pycba) by Colin Caprani
(AGPL-3.0-or-later), included with local changes, running on
[Pyodide](https://pyodide.org). The section designer follows the theory of
[sectionproperties](https://github.com/robbievanleeuwen/section-properties) by Robbie van
Leeuwen (MIT). Formulas are typeset with [KaTeX](https://katex.org) (MIT). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
