# One Image: The Fridge at 3 A.M.

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/cocolats18-svg/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d-entry/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/cocolats18-svg/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d-entry/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

## What the image shows

The inside of a fridge at 3 a.m., lit only by the warm glow of the fridge
bulb against the dark blue night. The leftovers are holding a secret
midnight meeting: a circle of food containers — tupperware tubs, a takeout
box, a pickle jar — seated around a tiny table on the middle shelf, while
one small container stands on a butter dish on the table, arm raised,
presenting to the circle. Off to the right, a milk carton stands guard by
the fridge door, shining a tiny flashlight beam back at the meeting. A
crescent-moon magnet on the back wall says what time it is. No words
anywhere — the joke is told by the food itself.

## How to run

Pure Python 3.13 standard library only — no Pillow, no numpy, no network.
The program rasterizes the scene with its own pixel buffer and shape
drawing, then encodes the PNG with `zlib` + `struct`.

```sh
python3 main.py
```

Writes one deterministic 768x768 PNG to `/output/entry.png`.

## License

MIT — see [LICENSE](LICENSE).
