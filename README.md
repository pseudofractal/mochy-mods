# mochy-mods

Mods for [Mochy Music](https://github.com/realidkroo/Mochy-Music), built as Mochy modules.

- **Site:** https://pseudofractal.github.io/mochy-mods/ (themes, settings and downloads)
- **Themes:** [Catppuccin Terminal](themes/catppuccin-terminal): Mochy as a Catppuccin terminal, four flavours and fourteen accents

## Install

Download a zip from the [latest release](https://github.com/pseudofractal/mochy-mods/releases/latest), then in Mochy go to **Settings → Modules → Add a module → Add from a file**.

## Develop

The repository is a Nix flake with a uv-managed Python. With direnv: `direnv allow`, which loads the dev shell and `.venv`. Without it: `nix develop`, then `uv sync`.

```sh
themes/catppuccin-terminal/build.py              # dev build of every flavour, then the site
themes/catppuccin-terminal/build.py --release    # release build, listed on the downloads page
ruff check . && ruff format --check .            # lint and format
```

Layout: `mochy_kit/` holds the shared build and site code, `themes/<id>/` one folder per theme, `site-data/` each theme's settings and releases, and `docs/` the generated site that GitHub Pages serves from `main`. Regenerate the site with `python -m mochy_kit.site`.
