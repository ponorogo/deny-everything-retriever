[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/ponorogo/deny-everything-retriever/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/ponorogo/deny-everything-retriever/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

# Deny Everything

An editorial cartoon drawn entirely in code: a golden retriever sits proudly
in the middle of a sofa cushion that has well and truly exploded — stuffing
erupting around its haunches, torn fabric flaps and snapped stitches at its
feet, fluff drifting across the arms, the rug and the air. On its head, a
perched wig of fluff and a small crooked halo. One paw is raised in perfect
innocence (a scrap of cushion fabric still clinging to it), the eyes slide
sideways, and the whole face wears the unshakeable calm of a dog who is
certain nothing happened. Even the paw-print picture on the wall hangs crooked.

## How it is drawn

`main.py` is pure Python standard library — no imaging package anywhere. It
rasterises bold outlined shapes (ellipses, rotated ellipses, scanline
polygons, rounded rectangles, thick polylines, and fluff clouds built as
unions of rimmed circles) into a 2048×2048 framebuffer, box-downsamples to
1024×1024 for anti-aliased edges, and writes the PNG by hand with `zlib` and
`struct`. Output goes to `$MAKEFUN_OUTPUT_DIR/entry.png`, defaulting to
`/output/entry.png`.

## Run

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 -P -s main.py
```
