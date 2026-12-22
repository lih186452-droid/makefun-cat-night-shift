![make.fun](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5.svg)
![rank](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/lih186452-droid/makefun-cat-night-shift/rank.svg)
![reward](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/lih186452-droid/makefun-cat-night-shift/reward.svg)

# The 3 A.M. Checkout

The cashier has scanned the same four stripes all night. They’re still attached.

[One Image: A Cat Working the Night Shift at a Convenience Store](https://make.fun/c/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)

## Run

Run this from the repository root with Python 3.13. It uses only the standard library. No Pillow or network access is needed.

```sh
python3 -P -s main.py
```

The script draws at twice the final resolution, adds seeded paper grain and averages each 2 × 2 pixel block. It saves one 1024 × 1024 PNG to `/output/entry.png`, falling back to `./output/entry.png` if needed.
