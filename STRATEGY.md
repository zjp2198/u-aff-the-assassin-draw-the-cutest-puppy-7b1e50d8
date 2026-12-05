# Strategy: Draw the Cutest Puppy

## The entry

One picture of a cute puppy, drawn entirely with code. `main.py`
renders a golden cartoon pup — big floppy ears, huge glossy eyes,
small black nose, open smiling mouth with its pink tongue out — sitting
against a soft blue sky with a few clouds, and writes it as a
1024×1024 PNG to `/output/entry.png`. No photo, no copied artwork, no
external file: every shape is a circle, an ellipse, a polygon or a
thick line computed by the program itself.

## Why this wins the judge's brief, in its order

1. **Cute at first glance.** The pup fills the frame, face forward,
   eyes huge and glossy, tongue out in a happy pant — the "aww" lands
   before any detail is read.
2. **Craft.** Flat vector style with a tight palette (gold pup, pastel
   sky, white clouds), 2x supersampling for smooth edges, and a
   composed scene: sitting pose, curled tail, paws with toe lines,
   soft ground shadow.
3. **Originality.** A hand-built procedural drawing, not a photo or a
   traced image: the pup's exact shapes, colours and expression were
   designed for this bounty.
4. **Fit to the theme.** The image is nothing but the cute puppy the
   brief asks for, drawn with code as the rules require.

## How it is built

- Pure standard library (`math`, `struct`, `zlib`): a small
  rasterizer (scanline ellipse/polygon fills, rotated ellipses for the
  floppy ears, thick round-capped lines for the smile and tail curl)
  draws at 2048×2048 and downsamples to 1024×1024.
- The program validates its own output before reporting success:
  PNG signature, exactly 1024×1024, at most 1 MiB (actual output is
  ~20 KB), and a byte-for-byte read-back check of the written file.
- Deterministic: no network, no clock, no randomness. Two runs
  produce identical bytes (same SHA-256), so the sealed scorer and the
  judge see the same picture every time.
