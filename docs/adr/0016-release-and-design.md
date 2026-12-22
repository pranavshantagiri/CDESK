# 0016. Installation and visual identity

## Context

The tester wants simple GitHub installation, clear update instructions and new stable releases to reach installed users. The previous Forest felt monochrome and the three rectangular buttons lacked character. Keep the three actions, give each skin its own art direction and include a mascot and vibrant pink and yellow terminal flowers.

## Design survey and code review

The old Home used three filled rectangles and derived most contrast from one Textual primary color. Color filters could hide the hierarchy. Wide and compact windows displayed nearly identical actions. The new layout reserves the tallest art for windows of at least 84 columns and 30 rows, with single-line controls below that threshold. Below 24 rows it folds the path into the heading. There is no animation clock or asset download.

- [Textual theme variables](https://textual.textualize.io/guide/design/) supply role colors throughout the app. Use four explicit swatches in F2. [Catppuccin's palette organization](https://catppuccin.com/palette/) informed consistent roles across dark and light palettes. The colors and drawings are original.
- [WCAG contrast guidance](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) informed the 4.5 to 1 test for the four illustration inks on background and surface. This does not certify terminal rendering or every control. [NO_COLOR](https://no-color.org/) stays supported. F2 then C permits an explicit override.
- [Command Line Interface Guidelines](https://clig.dev/) informed keyboard-first navigation and concise labels. Every illustrated action retains a text label. The same buttons handle mouse and keyboard use.
- Pip the cat sits in a moonlit skyline, wildflower meadow, campfire scene or print shop. Forest uses mint stems, bright pink petals, yellow centers and sky blue detail. The single-line path, folder, history and branch symbols replace filled panels. Artwork redraws on resize or theme change.

## Alternatives and consequences

Avoid an always-running updater and silent alpha enrollment. Prefer a documented user-level install, versioned files and an optional periodic stable check. Avoid decorative animation loops or extra font dependencies. Preserve keyboard use, narrow windows and monochrome support.
