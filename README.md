# A Cat Secretly Running a Christmas Bakery

[![make.fun bounty](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf.svg?utm_source=github&utm_medium=readme&utm_campaign=cat-bakery-entry)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=cat-bakery-entry)
[![rank](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/zalana28/cat-bakery-entry/rank.svg?utm_source=github&utm_medium=readme&utm_campaign=cat-bakery-entry)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=cat-bakery-entry)
[![reward](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/zalana28/cat-bakery-entry/reward.svg?utm_source=github&utm_medium=readme&utm_campaign=cat-bakery-entry)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=cat-bakery-entry)

Entry for the make.fun bounty [A Cat Secretly Running a Christmas Bakery: Picture Contest](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=cat-bakery-entry).

One square storybook picture: after closing time — CLOSED sign in the
snowy window, clock at midnight — an orange tabby in a tilted chef hat
and flour-dusted apron stands on a stool behind the counter of the
"Paw & Crumb" bakery, caught in the act. One paw is pressed to its
lips in a "shh", the other holds up a steaming tray of gingerbread
men, and its wide eyes glance sideways at whoever just walked in.
A brick oven glows with loaves inside, a rack of mince pies, loaves
and cupcakes stands ready, flour and paw prints dust the counter and
floor, string lights, a wreath and gingerbread houses warm the room,
and a mouse in a Santa hat peeks out of the flour sack with a cookie.

## How to run

Python 3, standard library only — no dependencies.

```sh
python3 main.py
```

Writes a 1024×1024 PNG to `/output/entry.png`, plus a best-effort copy
beside the script as `./entry.png` (guarded, so a read-only repo
directory is fine). The picture is rasterized from scratch at 2×
supersampling by a small painter in `main.py` (scanline ellipses and
polygons, Catmull-Rom strokes, parametric stars and hearts, a tiny
5×7 bitmap font for the two signs) and encoded as PNG with `zlib`.
Output is deterministic: byte-identical on every run.

## License

MIT — see [LICENSE](LICENSE).
