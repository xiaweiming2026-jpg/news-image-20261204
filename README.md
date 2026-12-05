# The World in One Day — Friday, 4 December 2026

[![news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/xiaweiming2026-jpg/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/xiaweiming2026-jpg/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204)

One picture that sums up the world's news of Friday, 4 December 2026 —
drawn entirely in code for the [make.fun news-image-20261204
bounty](https://make.fun/bounty/news-image-20261204).

This is the refreshed, full-day version: it replaces the midday edition
with the whole of 4 December, including the evening's news.

## The six stories

1. **Venezuela** — Edmundo Gonzalez comes home after 27 months in
   exile; Maria Corina Machado greets him in Caracas. *(AP / NPR)*
2. **Russia** — A blast kills five at the Sarov nuclear arms centre;
   officials say no radiation leaked. *(AP / Reuters)*
3. **Europe** — Moscow summons the UK and French envoys over a
   "transcript" both capitals call a forgery; Kyiv is hit again.
   *(AFP / Arab News)*
4. **Haiti** — Haitian and Salvadoran forces retake a power plant and
   coastguard base in gang-held Carrefour, by sea. *(AP / Reuters)*
5. **Climate** — The WMO warns the strongest El Nino on record will
   last well into 2027; November first passed 2°C. *(WMO / UN News)*
6. **United States** — Payrolls fall by 6,000 in November, far below
   a forecast gain of 86,000; joblessness is 4.0%. *(Reuters / BLS)*

Every story happened, or was first reported, on 4 December 2026.

## How it is made

`main.py` (Python 3, standard library only) draws the whole front
page: a hand-made 5x7 bitmap font, rectangles, lines, circles and
triangles for the six small pictures, and a hand-rolled PNG encoder.
No network, no randomness, no clock — running it twice writes the
same bytes.

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png — 1024x1024, well under 1 MiB
```

## License

MIT — see [LICENSE](LICENSE).
