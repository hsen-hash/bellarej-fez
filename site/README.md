# Bellarej over Fez

A static site: no build step, no server code.

## Host it
Upload this folder to any static host (Netlify Drop, Cloudflare Pages, GitHub Pages, Vercel).

The preview picture for X is set to `https://bellarej.app/og.jpg`. If you use another address, change `bellarej.app` everywhere in index.html.

To try it locally: `python3 -m http.server` in this folder, then open http://localhost:8000. Opening index.html by double-click will not work.

## The stories
`tales.js` holds every story in English, French and Arabic, `guide.js` places them in the city and `map.js` draws the map. `SOURCES.md` lists where each one comes from. To add a story, add a line to `tales.js`.

## Data and licences
- city.json: streets, walls, water, land use and building outlines from OpenStreetMap contributors and Microsoft ML Buildings, through Overture Maps (release 2026-12-16). This derived database is offered under the ODbL 1.0. Most plots inside the walls are generated, not surveyed.
- near.json, far.json: Copernicus DEM GLO-30, smoothed and resampled. (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.
- near.jpg, far.jpg: contains modified Copernicus Sentinel data 2026 (Sentinel-2, 13 March 2026). Tree positions use the 3 June 2026 image.
- stork-c.webp, stork-n.webp: plumage painted by code for this project.
- kit.json, beasts.json, cat.json, stork.json: original models made for this project with Blender and Python (doors, shops, arcades, gates, minarets, mule, stork, cat). Shops, doors and street details are illustrative, placed by code along the real lanes.
- person-*.json, skin-*.jpg: figures built with MakeHuman (CC0), clothes simulated in Blender.
- mat-c.jpg, mat-n.jpg: wall, ground, wood and cloth scans from Poly Haven (CC0), plus tile, carpet and carving patterns drawn for this project.
- PHOTOS.md: the Wikimedia Commons photographs collected as reference. None is copied into the site.
- vendor/three.module.min.js: three.js r170, MIT (see vendor/LICENSE).
- Fonts: Reem Kufi and Readex Pro, SIL Open Font License, loaded from Google Fonts.
