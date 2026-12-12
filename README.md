# mochy-mods

Mods for [Mochy Music](https://github.com/realidkroo/Mochy-Music), built as Mochy modules.

- **Site:** https://pseudofractal.github.io/mochy-mods/ (themes, settings and downloads)
- **Themes:** [Catppuccin Terminal](themes/catppuccin-terminal): Mochy as a Catppuccin terminal, four flavours and fourteen accents

## Install

Open the [downloads page](https://pseudofractal.github.io/mochy-mods/downloads/) and copy the link for your flavour, then paste it in Mochy under **Settings → Modules → Add a module**. Or download the zip from the same page and use **Add from a file**.

## Develop

The repository is a Nix flake with a uv-managed Python. With direnv: `direnv allow`, which loads the dev shell and `.venv`. Without it: `nix develop`, then `uv sync`.

```sh
themes/catppuccin-terminal/build.py              # dev build of every flavour, then the site
themes/catppuccin-terminal/build.py --release    # release build, listed on the downloads page
ruff check . && ruff format --check .            # lint and format
```

Layout: `mochy_kit/` holds the shared build and site code, `themes/<id>/` one folder per theme, `site-data/` each theme's settings and releases, and `docs/` the generated site that GitHub Pages serves from `main`. Regenerate the site with `python -m mochy_kit.site`.
