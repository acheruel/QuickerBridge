# QuickerBridge

Preliminary analysis of continuous bridge girders: moving-load envelopes, influence
lines, vibration modes and the CSA S6-25 truck load fraction FT, for girders of up to
7 spans. It runs in the browser; there is nothing to install.

**Open the app: https://acheruel.github.io/QuickerBridge/**

![QuickerBridge, envelopes of a two-span steel girder under CL-750-QC](docs/screenshots/envelopes.png)

*Version 1.06 · 2026-12-23 · Anthony Chéruel · [Version history](CHANGELOG.md)*

## Scope

- **Live loads:** CL-625, CL-750-QC (MTQ), AASHTO HL-93, Cooper E, maintenance or custom
  vehicles, S6 dynamic allowance, lane loads, pedestrian load. Clicking an extreme shows
  the load arrangement that produces it.
- **Structure:** pinned, roller, integral (fixed) or spring supports, simple spans, split
  piers, deck cut; steel plate girders, NEBT precast girders or direct EI, composite
  inertia, non-prismatic haunches.
- **Section designer:** any drawn cross-section (plates, angles, profiles, polygons,
  holes, several materials): A, I, S, Z, J, Cw, centroid, shear centre, shear areas, β.
- **Results:** V, M, deflection, reactions and EI diagrams, influence lines, vibration
  modes, imposed deformations, staged stresses, steel resistance (S6-25 Section 10),
  S6-25 FT (slab on girders, slabs, steel grid, aluminum and wood decks), Excel workbook
  (FR/EN), `.quickerbridge.json` projects and comparison of two projects.

![Section designer: web plate and four angles](docs/screenshots/section-designer.png)

## Use

- **Web:** open the link above in a recent Chrome, Edge or Firefox.
- **Offline:** download `QuickerBridge-v<version>-<date>.html` from the repository root or
  the releases and open it. An Internet connection is needed the first time, to download
  the calculation engine.

> **Indicative preliminary values only; not a substitute for detailed design.**
> Linear-elastic 1D beam, one traffic lane, longitudinal effects only. The author cannot
> be held liable for the results.

Validation: [VALIDATION.md](VALIDATION.md) · [NONPRISMATIC.md](NONPRISMATIC.md) ·
Development: [README_DEVELOPER.md](README_DEVELOPER.md)

## Credits and licence

The beam solver is [PyCBA](https://github.com/ccaprani/pycba) by Colin Caprani
(AGPL-3.0-or-later), included with local changes, running on
[Pyodide](https://pyodide.org). The section designer follows the theory of
[sectionproperties](https://github.com/robbievanleeuwen/section-properties) by Robbie van
Leeuwen (MIT). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
