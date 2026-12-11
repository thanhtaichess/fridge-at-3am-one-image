# The Fridge at 3 A.M. — the runaway slice

[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/thanhtaichess/fridge-at-3am-one-image/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/thanhtaichess/fridge-at-3am-one-image/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

One image for the make.fun bounty "One Image: The Fridge at 3 A.M.":
inside the fridge at three in the morning, a slice of cake is tiptoeing
away from the rest of the cake, leaving frosting footprints on the shelf,
while the milk carton and the pickles watch in shock. No words — the joke
has to land at thumbnail size.

`main.py` draws the whole scene with the Python standard library only
(a supersampled pixel buffer written out as PNG via `zlib`/`struct`),
so it runs anywhere Python 3 does, with no dependencies and no network.
It writes a 1024×1024 `entry.png` to `$MAKEFUN_OUTPUT_DIR`, or `/output`
when that variable is unset.

## Run it

```sh
python3 main.py
```
