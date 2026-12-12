# Catppuccin Terminal for Mochy

A whole-app [Catppuccin](https://catppuccin.com) theme for [Mochy Music](https://github.com/realidkroo/Mochy-Music) that makes the app feel like a TUI. Every part a module can reach is restyled in the look of the Terminal Vintage player. Album art is always shown as the real image; everything around it is square, monospaced, outlined and Catppuccin.

| Part | Manifest field | What it does |
| --- | --- | --- |
| Every Mochy screen | `theme` | Flavour colours, square corners, 1 dp outlines, no blur or cover tints, outlined dropdowns |
| Lyrics page | `theme.lyrics` | Terminal readout (`~/lyrics.lrc`, `❯` prompt, timestamps, cursor) |
| Queue | `theme.queue` | ASCII tree (`~/queue`), reorder and remove still work |
| Album / playlist headers | `theme.detailLayout` | Framed terminal header |
| Cold start | `theme.startup` | Typed boot lines |
| Home | `pages` → `home` | Title from the Home title setting (`~/music`), a `/ grep` search box that opens search, now playing, pinned, recent tracks, cover cards for Liked, Offline, Top 50 and Cached, your playlists, stats, `[ history ]` `[ stats ]` `[ audio lab ]` |
| Library | `pages` → `library` | `playlists / songs / albums / artists` tabs, the built-in playlist cover cards, `[ + new playlist ]`, numbered searchable songs |
| Playlist, album | `pages` → `playlist`, `album` | Boxed cover and title (playlists add their `~/music/<name>` path, albums `[ N TRACKS ]`), `[ ▶ play ]` `[ 󰒝 shuffle ]`, numbered searchable tracks; playlists end with `[ + add songs ]`, which opens search, where each song's menu adds it to a playlist |
| Artist | `pages` → `artist` | Banner (no edge blur), `> ABOUT`, `> TOP TRACKS`, albums, playlists, similar |
| Settings | `pages` → `mochy_settings` | `~/.config/mochy`: grep search, modules link, categories, module pages |
| Theme options | `pages` (`inSettings`), `actions` | All theme settings, player colours, and lyrics source, sync offset, translation and Mochy's romanisation-as-main switch, as a page in Mochy's settings and in the player's ••• menu |
| Nav bar | `bar` | Mantle bar, Nerd Font icons, `home / find / lib / cfg` labels, tmux-style accent underline, stepped flicker on press |
| Mini player pill, wide bar | `glass` + `shaders/glass.agsl` | Flat mantle with a 1 dp rim instead of frosted glass; accent underline on the mini player; flat colours on Android 7–9 |
| Lock screen | `lockScreen` (undocumented in the wiki) | `~/{queue}` header, big clock and date, now playing, `> ` lyric line, controls, `[ UNLOCK ]`. Pick **Module** as the lock screen style in the player's style picker |
| Mini player | `mini` | Uppercase title, artist with `1:23/3:45` at the end of the line (a long artist ends in `…` so the time always fits), a live centred `> ` lyric line (`> ...` between lines, so nothing jumps), previous, play/pause and next on mantle. Mochy fixes its height at 64 dp, which holds three lines of Maple Mono |
| Bottom sheets, bubble menu | `sheet`, `menu` | Square mantle panels with surface rows; the menu as full-width rows |
| Floating lyrics | `floating` | Square mantle bubble, accent sung line |
| Font | `font` with `"scope": "app"` | Maple Mono NF CN everywhere (see [Font and languages](#font-and-languages)) |
| Now playing | `player` | The Terminal Vintage TUI player recoloured, plus a blinking `█` cursor, a header clock and an optional inline queue tree: `~/{queue}` header, uppercase track info, codec badge, cover with a tap action you choose, `> ` lyrics, up next, five visualizer styles, volume and output device |

## Flavours and accents

All four Catppuccin flavours are supported: **Latte**, **Frappé**, **Macchiato** and **Mocha**. Every flavour comes with all 14 accents.

- **Accent** is a setting. Pick it on the module page, in the player's customise sheet, or on the theme options page. It sets Mochy's `accentColor` and recolours the theme, nav bar, sheets, menus, floating lyrics, mini player and player.
- **Flavour** is a separate module: `catppuccin-terminal-latte`, `-frappe`, `-macchiato` and `-mocha`. To switch, install the ones you want and enable one. The highest enabled one on the modules page wins, and the theme options page links to Modules for this.

### Why flavour can't be a setting

Mochy's module settings can't do it. From the source (`modules/web/WebModuleManifest.kt`, `modules/skin/SkinParser.kt`, `modules/skin/ActiveSkin.kt`):

| What a setting can do | Why it isn't enough |
| --- | --- |
| A colour field reads one setting (`"$accentColour\|#CBA6F7"`) | A flavour has to recolour background, surface, text, muted and line together, and each would need its own setting |
| A select option carries a `look` or `glass` | `look` only covers Mochy's own app settings (accent, pure black, blur...), not `theme.colors`, `bar`, `sheet`, `menu` or `floating` |
| A `set` / `toggle` caller or `tabs` block writes a setting | One key per tap, so a "Mocha" button can't write six colours |
| A colour's fallback (`"$a\|..."`) | Only a fixed hex, never another setting |

The other route would be five or six "Background / Surface / Text..." pickers that you'd have to keep in sync by hand, so building one module per flavour gives the better result.

### Latte

Latte is the one light flavour. Mochy assumes a dark app in a few places it doesn't let themes change:

- **Page headings:** drawn in fixed white. `build.py` turns them into body text for light flavours, which follows the theme's muted colour.
- **Hard-coded white elsewhere:** any Mochy screen that hard-codes white text or icons instead of using the theme's ink will be hard to read. The parts this theme draws itself (player, mini player, nav bar, sheets, menus, floating lyrics, pages) all use the palette.
- **Status bar icons:** Android chooses their colour; the theme can't.

Treat Latte as experimental until you've checked it on a phone.

## Font and languages

Song titles, artists and lyrics come in any language, and the font applies app-wide, so coverage matters as much as looks. Mochy accepts only a `regular` and a `bold` file, with no fallback list. Characters missing from those files fall back to Android's system fonts (usually Noto). They still render, just in a proportional font that doesn't match.

The theme ships **Maple Mono NF CN** 7.9 (monospaced, Nerd Font icons included):

| Script | Maple Mono NF CN | Geist Mono NF (previous) |
| --- | --- | --- |
| Latin, Vietnamese, Cyrillic | yes | yes |
| Greek | yes | no |
| Japanese kana, Chinese / Japanese kanji (CJK) | yes, at double width so it stays on the grid | no |
| Korean Hangul, Hebrew, Arabic, Devanagari, Thai | no, system fallback | no, system fallback |

The cost is size. The two files take 41 MB unpacked and about 19 MB zipped, inside Mochy's limits of 24 MB per file, 48 MB unpacked and 40 MB per zip. `build.py` checks all three limits, so there's little room left for other large assets.

To swap the font, replace the files in `module/fonts/` and update `font.regular` and `font.bold` in the template.

## Build

```sh
./build.py              # all flavours
./build.py mocha        # just one
./build.py --release    # publishable version, no dev tag
```

This produces `dist/catppuccin-terminal-<flavour>-<version>.mochyymodule.zip`. Run it in the repository's dev shell (see the [root README](../../README.md#setup)), which provides Python with `mochy_kit`, `magick` (ImageMagick) to centre glyphs, and `rsvg-convert` (librsvg), which renders the icon and banner from `art/*.template.svg` and the nav bar icons from the Nerd Font glyphs in `TAB_GLYPHS`. Rendering uses a private fontconfig pointing only at `module/fonts/`, so the art comes out the same on any machine.

The source files:

- `palettes.json`: the Catppuccin colours for each flavour.
- `module/manifest.template.json`: the module itself. Write colours as `{{base}}`, `{{mauve}}` and so on, and use `$accentColour|{{mauve}}` for anything that should follow the accent setting.
- `module/fonts/`: copied into every zip as it is.

The theme-specific parts are in `build.py`: palettes, art, playlist covers, the shell commands on section titles, and the Latte heading fix. The parts any theme needs come from [`mochy_kit`](../../mochy_kit) at the repository root.

The build fails if a template uses an unknown token, if a file the manifest references is missing, or if the module breaks one of Mochy's size limits: 256 KB manifest, 40 MB zip, 24 MB per unpacked file, 48 MB unpacked in total, 200 files.

It also fails on mistakes that Mochy ignores without a word, where the only sign on the phone is a block that never appears (`mochy_kit/validate.py`):

- a `when` condition or `$setting` colour naming a setting that doesn't exist
- an `@condition` Mochy doesn't define
- keyframes that are used but not defined
- an action opening a missing page
- page, header, customise or startup-line limits

## Testing

Every build gets a dev version made from the build time, `1.0.0-dev.MMDD.HHMM`, for example `catppuccin-terminal-mocha-1.0.0-dev.1211.2204.mochyymodule.zip`. The same text goes into the manifest, and Mochy shows it under the module as "From a file · v1.0.0-dev.1211.2204". That makes it easy to tell which zip on the phone is the newest and which one is installed.

Send the zip to the phone (for example with NectarLink) and add it from a file. Because the module id stays the same, it replaces the installed build. `--release` drops the dev tag for publishing.

**Logs.** With USB debugging on, run `adb logcat -s ModuleTest SourceModules ModuleMetadata ActiveSkin`. It shows why a shader failed to compile or a part was skipped.

## Install

Copy a zip to the phone, then in Mochy go to **Settings → Modules → Add a module → Add from a file** and turn the module on. Adding a zip with the same id again updates the module in place. From a GitHub link, Mochy installs only the **first** zip with `mochyymodule` in its name in the newest release (`GitHubReleases.kt`). Each flavour is its own release of [mochy-mods](https://github.com/pseudofractal/mochy-mods/releases), tagged `catppuccin-terminal-<flavour>-v<version>` with just its zip. Its release link installs that flavour in Mochy, since Mochy takes the first zip of the release it names. The downloads page lists every flavour with its checksum and copy-link button.

## Settings

The theme has about 60 settings in ten groups: theme, nav bar, home, library, song lists, playlists and albums, player, player colours, mini player, and lyrics and queue. They're all on the theme options page (Mochy's settings, or the player's ••• menu → Theme options); the player's customise sheet holds the twelve most used.

Every setting, with its default, options and colour swatches, is on the theme's docs page in the repository's site ([`docs/theme/catppuccin-terminal/docs/`](../../docs/theme/catppuccin-terminal/docs/)). Each build writes the settings to [`site-data/themes/catppuccin-terminal.json`](../../site-data/themes/catppuccin-terminal.json), grouped by the section titles of the theme options page. It stops if a setting is missing from that page, so the reference can't fall behind.

Settings that change a page's layout (recent tracks shown, library layout, song rows, filter box, cover size) work by shipping one copy of the block per value, each shown only for its value. A block in the template gets these from a `"vary"` entry; see `vary_block` in `mochy_kit/pages.py`.

## What's left that a module can't change

I checked this against Mochy's parsers (`modules/skin/*Parser.kt`, `modules/ModuleLooks.kt`, `modules/web/WebModuleManifest.kt`) rather than only the wiki. Everything those parsers accept that suits a TUI is used above. What isn't:

- **Unused on purpose:**
  - `theme.cover`, so album art stays a real image.
  - `theme.screen` (a whole-screen shader) and the CRT `glitch` motion: CRT effects, not TUI, and heavy.
  - `players`/`variants` (extra player styles) and custom player `sheets`.
  - Mochy's own `homeStyle` and `playerBackground`, which the takeover pages and the custom player replace.
- **Fixed by Mochy:**
  - Page headings in white (`ModulePageScreen.kt`).
  - The gap above the home title: takeover pages are padded by the 64 dp app bar height (`AppBarHeight`) even where no app bar is shown.
  - Live lyrics on pages: the `nowPlaying` and `lyrics` page blocks read the position through `rememberLivePosition`, which only ticks while the player sheet is open. On Home the line would freeze, so the lyric line lives in the mini player instead, which does update.
  - The player's lyrics: Mochy draws the romanisation or translation line itself (smaller, faded accent, not indented), and its "Romanisation as main line" setting only reaches Mochy's own lyrics page and the floating lyrics, not a theme's player.
  - Mochy's own repeat button shows the same icon for repeat-all and repeat-one, so the player and lock screen use text toggles: `󰑗 off`, `󰑖 all`, `󰑘 one` (and `󰒞 off` / `󰒝 on` for shuffle).
  - Search results (no page block exists for them).
  - The search icon in the settings search and in song-list filter boxes, and the filter box's "Filter songs" text. The **Filter box on song lists** setting hides the box.
  - Page text size: page text is one fixed size, so a playlist's path line can't be smaller than its song count.
  - Adding songs from a playlist page: Mochy has no picker for it, so `[ + add songs ]` opens search.
  - Mochy's title bars on sub-screens; only their colours and font follow the theme.
  - The settings safety strip.
  - Other player styles, recap and share cards, TV screens, Android dialogs and the status bar.

## Limitations

- Built against Mochy's wiki and source as of 10.2.0. `theme`, `bar`, `mini`, `sheet`, `menu` and `floating` need a recent Mochy; older versions ignore the fields they don't know.
- Mochy's other player styles, recap and share cards, TV screens and Android system popups are out of reach for any theme.
- Search keeps Mochy's own screen: a takeover page has no block for search results, so replacing it would lose them.
- On TUI pages, headings are drawn in plain white and body text in the theme's muted colour. Mochy fixes both colours (`ModulePageScreen.kt`), so headings aren't Catppuccin `text`.
- Taking over Settings adds Mochy's un-hideable safety strip (Modules and Original) at the top.
- Only one `theme` is active at a time: the highest look on the modules page that has one. The same goes for the font, the bar and the sheet style.

## Credits

- Inspired by `@ohhiadi`, `@serpentgg` and `@mxnuplz` on Discord.
- Palette: [Catppuccin](https://github.com/catppuccin/catppuccin) (MIT).
- Font: [Maple Mono](https://github.com/subframe7536/maple-font) NF CN, © The Maple Mono Project Authors, SIL Open Font License 1.1 (`module/fonts/OFL-MapleMono.txt`).
- The now playing screen is the Terminal Vintage / Terminal Velocity player by Adi, with Catppuccin colours, accent setting and footer swapped in. Its manifest has no licence, so ask Adi before publishing this module.

The player was ported from `.private/terminal-velocity-v2` (version 1.9) by swapping each colour:

| Terminal Vintage | Catppuccin |
| --- | --- |
| `#FFFFFF`, `ink` | `text` |
| `inkSoft`, `#BBBBBB` | `subtext0` |
| `#AAAAAA` | `overlay1` |
| `#555555` | `surface1` |
| `#444444` | `surface0` |
| `#080808` background | `base` |
| `$themeAccent` | `$accentColour` (Catppuccin accent) |
