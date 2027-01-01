# Packaging models and photography

- `build_packaging.py` builds every box, renders the site images and exports the 3D studio models.
- `packaging-range.blend` is an editable file with the main boxes. `studio-*.glb` are the studio boxes for other tools.
- `studio-models.js` is what the website loads (generated, do not edit).
- `artwork/artwork.html` holds the print designs; each becomes a PNG beside it.

Run from the project root:

1. Artwork (only if the designs change): `python3 -m http.server 8765`, then `node tools/export-artwork.mjs models/artwork`
2. Renders: `blender -b --factory-startup -P models/build_packaging.py -- render all /tmp/mh-renders 1 56` (use a scene name instead of `all` for one image)
3. Web images: `python3 tools/web-images.py /tmp/mh-renders`
4. Studio models: `blender -b --factory-startup -P models/build_packaging.py -- export`

## Rebuilding the web pages

The HTML files are generated. Edit `tools/site_content.py` (products, projects, services, FAQ) or `tools/partials/*.html` (home page and shared sections), then run `python3 tools/build-site.py` from the project folder. Edits made directly in the HTML files are lost on the next build. `python3 tools/check-links.py` checks every link and image.
