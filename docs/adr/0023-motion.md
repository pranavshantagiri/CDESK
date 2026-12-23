# 0023. Quiet motion on Home

2026-12-23 · Branch decision before implementation

The original mark lights up for 120–200 ms. The requested reference uses depth, quiet space and small changing points. A busy terminal, input or history must remain readable. Give each palette its own movement, allow an explicit choice and let the existing M switch disable everything.

We compared Textual 8.2.8 [Strip](https://textual.textualize.io/api/strip/), [timers](https://textual.textualize.io/api/timer/) and [style animations](https://textual.textualize.io/guide/animation/) with a full-screen canvas and pre-rendered frames. The installed MIT-licensed toolkit already handles clipping and terminal diffs. A Windows probe built and read 10,000 three-segment 96-column strips in 27 ms, excluding composition and I/O. A canvas over child terminals risks intercepting clicks and hiding text. Fixed art scales poorly on resize.

Paint only empty lines in the unused results area. Use bounded deterministic positions and one short timer sequence per arrival. Stop on input, modal or focus loss. Let menus fade in independently. Avoid perpetual polling and new dependencies. Verify text and widths, empty and populated Home, save and cancel, reduced motion, native reconnect and idle stop. Physical terminal rendering and battery cost need separate observation.
