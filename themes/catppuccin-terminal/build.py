#!/usr/bin/env python3
"""Build one Mochy module zip per Catppuccin flavour.

Mochy's theme colours can each follow only one module setting, so a flavour
can't be switched at runtime. Instead every `{{token}}` in the manifest and art
templates is filled from `palettes.json` and each flavour ships as its own
module (`catppuccin-terminal-<flavour>`).

Usage:
    ./build.py                 # every flavour
    ./build.py mocha frappe    # only these
    ./build.py --release       # every flavour as the release version, listed on the downloads page

Output: dist/catppuccin-terminal-<flavour>-<version>.mochyymodule.zip. Dev builds get a
version like 1.0.0-dev.1211.2105 (month, day, hour, minute), and the same text is the manifest
version that Mochy shows under the module ("From a file · v..."), so a zip on the phone can be
matched to what's installed. Each build also writes this theme's settings to `site-data/` and
regenerates the site in `docs/`. Run it inside the dev shell (direnv), or with `uv run`, so `mochy_kit` is installed.
Needs `rsvg-convert` (librsvg) to render the art and ImageMagick (`magick`) to centre glyphs.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

from mochy_kit.packaging import ZIP_SUFFIX, build_version, write_manifest, write_zip
from mochy_kit.pages import balance_card_spacing, expand_variants, page_images
from mochy_kit.reference import REPO_ROOT, publish_theme_reference, settings_reference
from mochy_kit.site import build_site
from mochy_kit.templating import fill_tokens, shader_rgb_tokens
from mochy_kit.validate import validate_manifest

ROOT = Path(__file__).resolve().parent

VERSION = "1.0.0"
THEME_ID = "catppuccin-terminal"
THEME_NAME = "Catppuccin Terminal"
THEME_SUMMARY = "Mochy as a Catppuccin terminal. 4 flavours, 14 accents."
# Discord handles of the people who inspired the theme, shown on its overview page.
INSPIRATION_CREDITS = ["@ohhiadi", "@serpentgg", "@mxnuplz"]
MODULE_DIR = ROOT / "module"
ART_DIR = ROOT / "art"
DIST_DIR = ROOT / "dist"
# The theme options page, whose section titles group the settings in the reference.
OPTIONS_PAGE_ID = "tui-config"
# Colour swatches in the reference show this flavour's values.
REFERENCE_FLAVOUR = "mocha"
STAGING_DIR = DIST_DIR / "staging"

MANIFEST_TEMPLATE = MODULE_DIR / "manifest.template.json"
STATIC_FOLDERS = ("fonts",)
ART_SIZES = {"icon": (512, 512), "banner": (1200, 600)}

# Nerd Font (Font Awesome) glyphs for the nav bar tabs, rendered to images/tab-<name>.png.
TAB_GLYPHS = {"home": "", "search": "", "library": "", "settings": ""}
TAB_ICON_SIZE_PX = 96
TAB_GLYPH_SHARE = 0.8

# Covers for Mochy's built-in playlists, which have no artwork of their own: a Nerd Font
# (Material Design) glyph over a diagonal gradient between two palette colours. The glyph is
# drawn in crust, which is dark on the pastel dark flavours and light on Latte's deeper colours.
SYSTEM_PLAYLIST_COVERS = {
    "liked": ("\U000f02d1", "red", "pink"),
    "offline": ("\U000f01da", "green", "teal"),
    "top": ("\U000f0538", "peach", "yellow"),
    "cached": ("\U000f01bc", "sapphire", "lavender"),
}
COVER_SIZE_PX = 256
COVER_GLYPH_SHARE = 0.45

# A text block with a "command" (not a Mochy key) becomes two: the label followed by the shell
# command in brackets, shown when this setting is on, and the bare label otherwise. Pages, the
# player and the lock screen all use it, so one switch covers every section title.
SECTION_COMMAND_SETTING = "showCommands"
# File names in a command are written «like this» in the template and spelled in the style this
# setting picks, so "cat «now playing»" reads cat now-playing, cat now_playing or cat NowPlaying.
NAME_STYLE_SETTING = "nameStyle"
MARKED_NAME = re.compile(r"«([^»]+)»")
NAME_STYLES = {
    "kebab": lambda words: "-".join(words),
    "snake": lambda words: "_".join(words),
    "pascal": lambda words: "".join(word.capitalize() for word in words),
}


def demote_headings(blocks: list[dict]) -> None:
    for block in blocks:
        if block.get("type") == "heading":
            block["type"] = "text"
        demote_headings(block.get("blocks", []))


def adapt_for_light_flavour(manifest: dict) -> None:
    """Mochy draws page headings in fixed white (ModulePageScreen.kt), which vanishes on a light
    background. Body text follows the theme's muted colour, so light flavours use that instead."""
    for page in manifest.get("pages", []):
        demote_headings(page["blocks"])


def spell_command(command: str, style: str) -> str:
    return MARKED_NAME.sub(lambda match: NAME_STYLES[style](match.group(1).split()), command)


def command_variants(block: dict) -> list[dict]:
    """The block's forms: with its command when the setting is on (one per file name style when
    the command names files), and the bare label otherwise. Bio blocks carry their label in
    "title", text blocks in "text". [block] itself is not changed."""
    label_field = "title" if block["type"] == "bio" else "text"
    command = block["command"]
    outer_condition = block.get("when")
    bare = {key: value for key, value in block.items() if key not in ("command", "when")}
    without_command = {**bare, "when": f"!{SECTION_COMMAND_SETTING}"}

    def labelled(spelled: str, condition: str) -> dict:
        return {**bare, label_field: f"{bare[label_field]}  [{spelled}]", "when": condition}

    if MARKED_NAME.search(command):
        styled = [labelled(spell_command(command, style), f"{NAME_STYLE_SETTING}={style}") for style in NAME_STYLES]
        with_command = {"type": "column", "gap": 0, "when": SECTION_COMMAND_SETTING, "blocks": styled}
    else:
        with_command = labelled(command, SECTION_COMMAND_SETTING)
    # One column holds every form: Mochy puts a gap after each page block, even a hidden one, but
    # none between a column's children. A block takes one condition, so the block's own moves here.
    column = {"type": "column", "gap": 0, "blocks": [with_command, without_command]}
    if outer_condition is not None:
        column["when"] = outer_condition
    return [column]


def expand_section_commands(blocks: list[dict]) -> list[dict]:
    expanded = []
    for block in blocks:
        if "blocks" in block:
            block = {**block, "blocks": expand_section_commands(block["blocks"])}
        expanded += command_variants(block) if "command" in block else [block]
    return expanded


def render_manifest(values: dict[str, str], destination: Path) -> None:
    text = fill_tokens(MANIFEST_TEMPLATE.read_text(encoding="utf-8"), values, MANIFEST_TEMPLATE)
    manifest = json.loads(text)
    for page in manifest["pages"]:
        page["blocks"] = expand_variants(expand_section_commands(page["blocks"]))
        balance_card_spacing(page["blocks"])
    for scope in (manifest["player"], manifest["lockScreen"]):
        for part in ("header", "blocks"):
            if part in scope:
                scope[part] = expand_section_commands(scope[part])
    if values["appearance"] == "light":
        adapt_for_light_flavour(manifest)
    problems = validate_manifest(manifest)
    if problems:
        raise ValueError("manifest problems:\n  " + "\n  ".join(problems))
    referenced = [manifest["icon"], manifest["banner"], manifest["font"]["regular"], manifest["font"]["bold"]]
    referenced += [tab["icon"] for tab in manifest["bar"]["tabs"] if "icon" in tab]
    referenced.append(manifest["glass"]["shader"])
    referenced += [image for page in manifest["pages"] for image in page_images(page["blocks"])]
    write_manifest(manifest, destination)
    missing = [path for path in referenced if not (destination / path).is_file()]
    if missing:
        raise FileNotFoundError(f"manifest references files that were not staged: {missing}")


def bundled_font_environment() -> dict[str, str]:
    """Point fontconfig at module/fonts only, so the art renders in the shipped font on any machine."""
    config_dir = DIST_DIR / "fontconfig"
    config_dir.mkdir(parents=True, exist_ok=True)
    config_file = config_dir / "fonts.conf"
    config_file.write_text(
        '<?xml version="1.0"?>\n<fontconfig>\n'
        f"  <dir>{MODULE_DIR / 'fonts'}</dir>\n"
        f"  <cachedir>{config_dir / 'cache'}</cachedir>\n"
        "</fontconfig>\n",
        encoding="utf-8",
    )
    return {**os.environ, "FONTCONFIG_FILE": str(config_file)}


def rasterise(svg: str, size: tuple[int, int], output: Path, environment: dict[str, str]) -> None:
    width, height = size
    subprocess.run(
        ["rsvg-convert", "--width", str(width), "--height", str(height), "--format", "png", "--output", str(output)],
        input=svg.encode("utf-8"),
        env=environment,
        check=True,
    )


def glyph_svg(glyph: str, font_px: float, colour: str) -> str:
    """The glyph on a canvas three times its size, so wide Nerd Font glyphs, which overflow their
    one-cell advance, are never clipped. `centre_glyph` trims the spare room afterwards."""
    canvas = round(font_px * 3)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{canvas}" height="{canvas}">'
        f'<text x="50%" y="50%" dominant-baseline="central" text-anchor="middle" '
        f'font-family="Maple Mono NF CN" font-size="{font_px:g}" fill="{colour}">{glyph}</text></svg>'
    )


def centre_glyph(glyph: str, font_px: float, colour: str, canvas_px: int, output: Path, environment: dict) -> None:
    """Render the glyph and centre its inked box on a square transparent canvas. Centring on the
    ink rather than the text advance is what keeps icons from sitting off to one side."""
    raw = output.with_suffix(".raw.png")
    raw_size = round(font_px * 3)
    rasterise(glyph_svg(glyph, font_px, colour), (raw_size, raw_size), raw, environment)
    subprocess.run(
        [
            "magick",
            str(raw),
            "-trim",
            "+repage",
            "-background",
            "none",
            "-gravity",
            "center",
            "-extent",
            f"{canvas_px}x{canvas_px}",
            str(output),
        ],
        check=True,
    )
    raw.unlink()


def gradient_svg(start: str, end: str, size: int) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{start}"/><stop offset="1" stop-color="{end}"/></linearGradient></defs>'
        f'<rect width="{size}" height="{size}" fill="url(#g)"/></svg>'
    )


def render_playlist_cover(name: str, values: dict[str, str], images_dir: Path, environment: dict) -> None:
    glyph, start, end = SYSTEM_PLAYLIST_COVERS[name]
    size = COVER_SIZE_PX
    cover = images_dir / f"playlist-{name}.png"
    glyph_png = images_dir / f"playlist-{name}.glyph.png"
    rasterise(gradient_svg(values[start], values[end], size), (size, size), cover, environment)
    centre_glyph(glyph, size * COVER_GLYPH_SHARE, values["crust"], size, glyph_png, environment)
    subprocess.run(["magick", str(cover), str(glyph_png), "-composite", str(cover)], check=True)
    glyph_png.unlink()


def render_art(values: dict[str, str], destination: Path) -> None:
    images_dir = destination / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    environment = bundled_font_environment()
    for name, size in ART_SIZES.items():
        template = ART_DIR / f"{name}.template.svg"
        svg = fill_tokens(template.read_text(encoding="utf-8"), values, template)
        rasterise(svg, size, images_dir / f"{name}.png", environment)
    # white on transparent: the bar tints tab icons with its colour and active colour
    for tab, glyph in TAB_GLYPHS.items():
        font_px = TAB_ICON_SIZE_PX * TAB_GLYPH_SHARE
        centre_glyph(glyph, font_px, "#FFFFFF", TAB_ICON_SIZE_PX, images_dir / f"tab-{tab}.png", environment)
    for name in SYSTEM_PLAYLIST_COVERS:
        render_playlist_cover(name, values, images_dir, environment)


def render_shaders(values: dict[str, str], destination: Path) -> None:
    shaders_dir = destination / "shaders"
    shaders_dir.mkdir(parents=True, exist_ok=True)
    for template in sorted((MODULE_DIR / "shaders").glob("*.agsl")):
        source = fill_tokens(template.read_text(encoding="utf-8"), values, template)
        (shaders_dir / template.name).write_text(source, encoding="utf-8")


def build_flavour(flavour_id: str, palette: dict[str, str], version: str) -> Path:
    values = {**palette, **shader_rgb_tokens(palette), "flavourId": flavour_id, "version": version}
    staging = STAGING_DIR / flavour_id
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    for folder in STATIC_FOLDERS:
        shutil.copytree(MODULE_DIR / folder, staging / folder)
    render_shaders(values, staging)
    render_art(values, staging)
    render_manifest(values, staging)

    zip_path = DIST_DIR / f"{THEME_ID}-{flavour_id}-{version}{ZIP_SUFFIX}"
    write_zip(staging, zip_path)
    return zip_path


def write_settings_reference(palette: dict[str, str], new_releases: list[dict]) -> Path:
    """Publish the settings, and the releases when this is one, to `site-data/`."""
    values = {**palette, **shader_rgb_tokens(palette), "flavourId": REFERENCE_FLAVOUR, "version": VERSION}
    manifest = json.loads(fill_tokens(MANIFEST_TEMPLATE.read_text(encoding="utf-8"), values, MANIFEST_TEMPLATE))
    theme = {
        "id": THEME_ID,
        "name": THEME_NAME,
        "summary": THEME_SUMMARY,
        "version": VERSION,
        "credits": INSPIRATION_CREDITS,
    }
    return publish_theme_reference(theme, settings_reference(manifest, OPTIONS_PAGE_ID), new_releases)


def release_file(flavour_id: str, zip_path: Path) -> dict:
    """What a download page lists for one zip: its flavour, name, size and checksum."""
    data = zip_path.read_bytes()
    return {
        "flavour": flavour_id,
        "file": zip_path.name,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def release_record(file: dict, release_date: str) -> dict:
    """One GitHub release per flavour, holding only its zip. Mochy's release link takes the first zip
    of the release it names, so a tag per flavour makes the link install that flavour."""
    flavour_id = file["flavour"]
    return {
        "tag": f"{THEME_ID}-{flavour_id}-v{VERSION}",
        "version": VERSION,
        "date": release_date,
        "files": [file],
    }


def parse_arguments(flavours: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build Catppuccin Terminal module zips.")
    parser.add_argument(
        "flavours",
        nargs="*",
        choices=flavours,
        metavar="FLAVOUR",
        help=f"flavours to build ({', '.join(flavours)}); default all",
    )
    parser.add_argument(
        "--release",
        action="store_true",
        help=f"build every flavour as version {VERSION} (no dev tag) and add it to the downloads",
    )
    return parser.parse_args()


def main() -> int:
    palettes = json.loads((ROOT / "palettes.json").read_text(encoding="utf-8"))
    arguments = parse_arguments(list(palettes))
    for tool, package in (("rsvg-convert", "librsvg"), ("magick", "ImageMagick")):
        if shutil.which(tool) is None:
            print(f"{tool} not found; install {package} to render the art", file=sys.stderr)
            return 1

    if arguments.release and arguments.flavours:
        print("--release builds every flavour, so it can't be combined with flavour names", file=sys.stderr)
        return 1

    version = build_version(VERSION, arguments.release)
    DIST_DIR.mkdir(exist_ok=True)
    files = []
    for flavour_id in arguments.flavours or list(palettes):
        zip_path = build_flavour(flavour_id, palettes[flavour_id], version)
        files.append(release_file(flavour_id, zip_path))
        print(f"built {zip_path.relative_to(ROOT)} ({zip_path.stat().st_size / 1e6:.1f} MB)")
    releases = []
    if arguments.release:
        today = date.today().isoformat()
        releases = [release_record(file, today) for file in files]
    reference_path = write_settings_reference(palettes[REFERENCE_FLAVOUR], releases)
    print(f"wrote {reference_path.relative_to(REPO_ROOT)}")
    print(f"wrote {build_site()} site pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
