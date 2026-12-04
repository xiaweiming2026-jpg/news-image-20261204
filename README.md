[![make.fun](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/xiaweiming2026-jpg/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/xiaweiming2026-jpg/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204)

# The World in One Day — Friday, 4 December 2026

A single 1024x1024 infographic summing up the world news of Friday
4 December 2026. `main.py` (Python 3.13, standard library only, no
network) draws it from scratch — a hand-built 5x7 bitmap font and a
small PNG encoder on top of `zlib` — and writes `entry.png`.

## The six stories

1. **Kim returns home after China visit** — North Korea's Kim Jong Un
   crossed back by private train at dawn on Friday, ending his first
   state visit to China, after talks with Xi Jinping in Beijing and
   tours of Tianjin port and a dairy plant. (Reuters, KCNA)
2. **Gonzalez ends 2 years in exile** — Venezuelan opposition leader
   Edmundo Gonzalez landed in Caracas late Thursday after more than
   two years in exile in Spain, met by Maria Corina Machado and
   crowds chanting "Freedom!". (AP, AFP)
3. **Strongest El Nino on record** — The WMO says the current El Nino
   is the strongest since modern measurements began in 1950 and will
   run well into 2027; November was the first month on record more
   than 2C above pre-industrial levels. (WMO, Reuters)
4. **500 troops for Gaza in 60 days** — The US-led International
   Stabilization Force aims to deploy up to 500 troops to Gaza within
   60 days, first to Rafah; Morocco and Uganda are likely to go
   first, and no US troops will enter Gaza. (Reuters, Arab News)
5. **Nepal flood toll now 5,366** — Nepal declared dead 3,915 people
   missing since the 26 August glacial flood on the Nepal-China
   border, taking the toll to 5,366; 623 of the dead were foreign
   nationals from 19 countries. (AFP, CNN)
6. **EU charges Meta over scam ads** — The European Commission
   preliminarily found Meta in breach of the Digital Services Act:
   millions of deceptive ads on Facebook and Instagram drew billions
   of impressions, and a fine of up to 6% of global turnover is
   possible. (Reuters, European Commission)

## How to run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

That writes `out/entry.png` (1024x1024, under 1 MiB). Running it twice
produces byte-identical output. Without `MAKEFUN_OUTPUT_DIR` it writes
to `/output/entry.png`.

## Bounty

[Sum up 4 December's world news in one image](https://make.fun/bounty/news-image-20261204)
— make.fun, $100 across 50 paid places, entries close 2026-12-06 08:00
(Kuala Lumpur time).
