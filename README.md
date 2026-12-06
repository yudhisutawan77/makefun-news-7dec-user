# Today's News in One Image — Monday 7 December 2026

[![Rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/yudhisutawan77/makefun-news-7dec-user/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)
[![Reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/yudhisutawan77/makefun-news-7dec-user/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)
[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202.svg)](https://make.fun)

Entry for the [make.fun](https://make.fun) bounty **"Today's News in One Image: sum up Monday 7 December 2026"** — a program that draws one newspaper front page (1024x1024 PNG) summing up the world news of Monday 7 December 2026.

## The page

**THE MONDAY WORLD** — six real, sourced stories from the Monday 7 December 2026 news cycle:

| Story | Source |
|---|---|
| Lead: Gunmen storm Barrick's Reko Diq copper mine in Pakistan — nine killed, work halted | Reuters / AP |
| Israel says Hamas military chief Nafez Sbeih killed in Gaza strike | Reuters |
| Arrest at Bondi Beach hours before the "We Are One" remembrance vigil | AFP |
| 120 foreigners arrested in a Colombo cyber-scam centre raid | AFP |
| Houthi missile hits a pier at Saudi Arabia's Farasan Port | AFP |
| MI6 chief Blaise Metreweli warns of AI peril in Doha | Reuters |

Every story names its source and the date, Monday 7 December 2026, on the page itself. Each card has a small drawn scene (desert mine, Gaza skyline, Bondi beach, server raid, Red Sea ship, AI network).

## How it works

`main.py` is a single self-contained program using **only the Python standard library** — no Pillow, no network, no randomness. It paints the front page onto an RGB raster (flat shapes + a bitmap font baked in as data) and encodes the PNG with `zlib`/`struct`. The output is byte-identical on every run.

The bitmap font is DejaVu Sans Bold, rendered once at build time by `gen_atlas.py` (build machine only) into the `GLYPHS` table inside `main.py`; at run time the program only unpacks those bits.

## Run it

```sh
python3 -P -s main.py
```

Output path resolution: `ENTRY_OUT` (file or directory) → `MAKEFUN_OUTPUT_DIR` → `/output/entry.png` → `./entry.png` (last resort). The image is 1024x1024 and under the 1 MiB gate (about 59 KB).

## License

MIT — see [LICENSE](LICENSE).
