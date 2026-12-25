# NXForge Themes

Universal launcher + touch-control themes for
[NXForge](https://github.com/alfaizusman/nxforge) builds.

Pick a color and a background image when you run the workflow — the
launcher (main screen + inner settings), Play button, and touch
controls come out themed for your game. Persona 3 blue, Persona 5 red,
Zelda green, Mario red.

## How it works

NXForge clones this repo in the runner, then `engine/apply_theme.py`
patches the checked-out NXNative source before building:

- `theme_color` — hex color, e.g. `#2563EB`
- `background_url` — your image link (or SteamGridDB art, planned)
- `theme_style` — button shape preset: `pill`, `angled`, `plaque`,
  `brush`, `outline`

Theming is optional and off by default. If a patch ever fails, the
build continues with the normal look instead of dying.

## Roadmap

1. ✅ Theme engine v1: background art + accent color + Play button
2. Test on PAYDAY 2
3. SteamGridDB auto-art by game name + custom image URL
4. Button style presets
5. Touch-control colors matching the theme
6. Promote to public NXForge

## Layout

- `engine/` — the patcher applied to NXNative in the runner
- `themes/` — per-game presets (color, style, art link)
- `tools/` — art fetching helpers

No game files are included. Bring your own dump and keys, as with NXForge.
