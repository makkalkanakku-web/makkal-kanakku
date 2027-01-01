# Vendored libraries (site build only, loaded lazily)

| File | Library | Version | Licence | Rebuild |
|---|---|---|---|---|
| charts-lite.js | Apache ECharts (treemap, bar, tooltip, grid, aria, canvas), with d3 code inside it | 6.1.0 | Apache-2.0; the d3 code BSD-3-Clause | see `vendor-build/` |
| charts-lite.js | zrender | 6.1.0 | BSD-3-Clause | same |
| charts-lite.js | tslib | 2.3.0 | 0BSD | same |

The full licence texts are in `LICENSES.txt`, which is copied to the website beside the file. The bundled file itself keeps only part of them.

The 3D scenes use no library. The project's own code draws them: `src/village/scene.js`.

**Is this the real library?** Rebuild it and compare: `cd vendor-build && npm ci && npm run build`. The file must not change. On 31 December 2026 a rebuild from the installed packages gave the same bytes.

SHA-256 of `charts-lite.js`: `cb81ae0678c42854a2622217626b66bc174b63c9c78b2495bdda64f9871aaf91`
