# Vector download page

Static page, no build step. GitHub Pages deploys this folder from `main`
through `.github/workflows/pages.yml`.

- Download buttons point to `releases/latest/download/<asset>` on GitHub.
  When a new release changes the DMG file name, update the links, version,
  size and SHA-256 in `index.html` together.
- `squircle.js` replaces CSS radii on `.sq` elements with curvature-continuous
  (G2) clip paths. Set the corner size with `data-r`.
- `assets/icon.svg` is the Vector rocket mark on a G2 squircle tile.

Preview locally: `python3 -m http.server 8957 --bind 127.0.0.1 --directory site`.
