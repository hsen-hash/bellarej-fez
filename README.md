# Bellarej over Fez

![Storks over the medina of Fez](site/og.jpg)

Fly over the medina of Fez as a stork, walk its lanes as a cat, and find 44 stories where they happened. It runs in the browser, in English, French and Arabic.

**Play it: https://bellarej.app**

*Bellarej* (بلارج) is the Moroccan word for the white stork.

## Run it

There is nothing to install or build.

```
cd site
python3 -m http.server 8123
```

Open http://localhost:8123. Opening `index.html` by double-click will not work, because browsers block modules loaded from files.

## What is where

| Folder | Contents |
|---|---|
| `site/` | The whole website. Upload this folder to any static host |
| `site/tales.js` | The stories. To add one, add a line; sources go in `site/SOURCES.md` |
| `blender/` | Scripts that make the buildings, animals, people and materials |
| `data/` | Scripts that turn open map, terrain and satellite data into the city |
| `tests/` | Browser tests with Playwright |
| `film/` | Scripts that render the demo films and their music |

The scripts in `blender/`, `data/` and `film/` are the ones used to make the project, shared as they are. They expect source files that are not in this repository (MakeHuman, Poly Haven scans, map extracts) and write temporary files to `work/`, or to the folder named in the `WORK` variable. The website does not need them.

## Tests

With the server above running and Playwright installed (`npm i playwright && npx playwright install chromium`):

```
node tests/play.js logic
node tests/play.js desk
node tests/play.js phone
```

## What is accurate and what is not

Streets, city walls, water and hills come from open data. Most house plots inside the walls are generated. Monuments are modelled from photographs and simplified, and prayer halls are left out. Corrections from people who know Fez are welcome, and so are better French and Arabic texts.

## Licences

Code is MIT. Stories and models are CC BY 4.0. The map data is ODbL. See [LICENCES.md](LICENCES.md).

## Thanks

Inspired by [David Lázaro's Alhambra](https://alhambra.lazaroes.com/en/). None of its code or assets is used.
Built with [three.js](https://threejs.org), Blender, [OpenStreetMap](https://www.openstreetmap.org/copyright), [Overture Maps](https://overturemaps.org), Copernicus, MakeHuman and Poly Haven. Made with the help of Claude Code.
