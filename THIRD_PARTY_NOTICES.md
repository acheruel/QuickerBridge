# Third-party notices

QuickerBridge embeds and distributes PyCBA source code so that it can run inside
Pyodide in the browser. PyCBA is licensed under the GNU Affero General Public
License v3.0 or later. Its complete license text is preserved at
`vendor/pycba/LICENSE` and as `pycba-LICENSE.txt` inside the browser source bundle.

Vendored PyCBA provenance: upstream commit
`89fb9323433308739e2da9f51f9a1023a21bbd2d`, version 1.0.1. The local distribution
adds the CL-750-QC vehicle getter and its regression test, accelerates
non-prismatic fixed-end-force integration in beam.py, and corrects the end
shears of pinned–pinned members (element type 4) under asymmetric loads in
load.py and beam.py (v0.8.6, used by isostatic spans). See the three
pycba-*.patch files for these changes. The code of QuickerBridge
itself is under the GPL-3.0-or-later (`LICENSE`). Section 13 of the GPL allows the
combination with PyCBA, which stays under the AGPL-3.0-or-later: the site therefore
offers its complete source, `QuickerBridge-source.zip` and this repository.

## sectionproperties

The section designer (`quickerbridge/drawn_section.py`, v1.06) follows the finite element
formulation and the sign conventions of
[sectionproperties](https://github.com/robbievanleeuwen/section-properties). The package
itself is not distributed: the calculation is rewritten with NumPy and its own mesher.
`tests/section_designer/reference.json` holds values computed with version 3.10.2.

> MIT License
>
> Copyright © 2025 Robbie van Leeuwen
>
> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.

## KaTeX

The formulas of the resistance calculation sheet are drawn by
[KaTeX](https://github.com/KaTeX/KaTeX) 0.19.1, distributed unmodified in
`dist/vendor/katex/katex.min.js` and inside the portable HTML. `katex.css` is its style
sheet with the six fonts that the sheet uses (Main regular, Math italic, Size 1 to 4)
embedded as WOFF2 data; the other fonts are left out.

> The MIT License (MIT)
>
> Copyright (c) 2013-2020 Khan Academy and other contributors
>
> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.
