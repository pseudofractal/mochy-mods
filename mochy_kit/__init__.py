"""Build helpers shared by every theme in this repository: Mochy's limits and quirks, the page
transforms that work around them, packaging, and the settings reference for the docs site.

A theme's `build.py` keeps what is its own (palettes, art, its template conventions) and calls
these for the rest:

- `templating`: `{{token}}` filling for manifest, art and shader templates.
- `pages`: `"vary"` blocks that follow a setting, and centred card content.
- `packaging`: dev versions, the manifest size check and reproducible zips within Mochy's limits.
- `validate`: what Mochy's parsers would silently drop.
- `reference`: the per-theme settings and release history in `site-data/`.
- `site`: generates the GitHub Pages site in `docs/` from that data.
"""
