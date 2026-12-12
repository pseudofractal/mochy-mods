"""`{{token}}` templates: manifests, SVG art and shaders are written once and filled per variant."""

import re
from pathlib import Path

TOKEN = re.compile(r"\{\{(\w+)\}\}")
HEX_COLOUR = re.compile(r"#[0-9A-Fa-f]{6}")
CHANNEL_MAX = 255


def fill_tokens(template: str, values: dict[str, str], source: Path) -> str:
    """Replace every `{{name}}` in [template] with values[name].

    Raises KeyError naming [source] for a token with no value, so a typo fails the build instead of
    shipping literal braces."""

    def replace(match: re.Match) -> str:
        name = match.group(1)
        if name not in values:
            raise KeyError(f"{source.name}: unknown token {{{{{name}}}}}")
        return values[name]

    return TOKEN.sub(replace, template)


def shader_rgb_tokens(palette: dict[str, str]) -> dict[str, str]:
    """`{{mantleRgb}}` → "0.0941, 0.0941, 0.1451": shaders can't read hex or settings for colours.
    Only `#RRGGBB` values get a token; other palette entries are left out."""
    tokens = {}
    for name, value in palette.items():
        if not HEX_COLOUR.fullmatch(value):
            continue
        channels = (int(value[i : i + 2], 16) / CHANNEL_MAX for i in (1, 3, 5))
        tokens[f"{name}Rgb"] = ", ".join(f"{channel:.4f}" for channel in channels)
    return tokens
