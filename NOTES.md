# Notes

- Bounty: u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf
  "A Cat Secretly Running a Christmas Bakery: Picture Contest",
  $2 pot, opened 2026-12-23T09:05Z, deadline 2026-12-26T09:05Z.
- Kit contract: program (main.py, python3) writes one image to
  /output/entry.png; gate = whole PNG/JPEG, <= 1 MiB, 1024x1024.
  main.py also writes a best-effort entry.png beside itself, guarded
  by try/except for read-only repo dirs.
- Approach: fresh stdlib-only rasterizer authored for this entry (2x
  supersampling, scanline spans, Catmull-Rom strokes, 5x7 bitmap
  font), PNG via zlib. No PIL needed in the judge env.
- Judge criteria mapped: cat clearly in charge (chef hat, apron,
  counter, tray held high); the secret (CLOSED sign, midnight clock,
  snowy night window, "shh" paw, sideways caught glance, flour paw
  prints); holiday warmth (glowing brick oven, gingerbread men and
  houses, mince pies, wreath, string lights, candy canes); original
  touch (mouse accomplice in a Santa hat in the flour sack, "Paw &
  Crumb" plaque).
- Verified: 1024x1024, byte-identical reruns (sha256 checked twice),
  visual check of the rendered entry.png.
