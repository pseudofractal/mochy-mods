"""Each theme's settings and release history, written by its build to `site-data/themes/<id>.json`.

The site generator (`mochy_kit.site`) reads these files and writes the pages in `docs/`. Settings are
grouped by the section titles on the theme's options page, so the docs read in the same order as the phone.
"""

import json
from pathlib import Path

from mochy_kit.templating import HEX_COLOUR

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_DATA_DIR = REPO_ROOT / "site-data" / "themes"

SECTION_TITLE_PREFIX = "> "


def option_entry(option: dict | str) -> dict:
    """One option as `{"value", "label"}`, with a `colour` when its value is a hex colour. A bare
    string option is its own value and label."""
    if not isinstance(option, dict):
        option = {"value": option}
    value = option["value"]
    entry = {"value": value, "label": option.get("label", value)}
    if HEX_COLOUR.fullmatch(value):
        entry["colour"] = value
    return entry


def default_label(setting: dict, options: list[dict]) -> str:
    """What the docs show as the default: "on" or "off" for a toggle, else the label of the option
    whose value is the default (or the raw default when no option matches)."""
    default = setting.get("default", "")
    if setting["type"] == "toggle":
        return "on" if default == "true" else "off"
    return next((option["label"] for option in options if option["value"] == default), default)


def setting_entry(setting: dict) -> dict:
    options = [option_entry(option) for option in setting.get("options", [])]
    return {
        "key": setting["key"],
        "label": setting["label"],
        "type": setting["type"],
        "default": default_label(setting, options),
        "description": setting.get("description", ""),
        "options": options,
    }


def settings_reference(manifest: dict, options_page_id: str) -> list[dict]:
    """Every module setting as `{"title", "settings"}` groups, one per section title on the page
    [options_page_id]: a text block starting "> ". Pass the manifest before any transform that
    rewrites those titles.

    Raises ValueError if a setting is missing from that page, so a new setting can't be left out
    of the docs, and StopIteration if there is no such page."""
    settings = {setting["key"]: setting for setting in manifest["settings"]}
    options_page = next(page for page in manifest["pages"] if page["id"] == options_page_id)
    groups: list[dict] = []
    for block in options_page["blocks"]:
        is_section_title = block.get("type") == "text" and block["text"].startswith(SECTION_TITLE_PREFIX)
        if is_section_title:
            groups.append({"title": block["text"].removeprefix(SECTION_TITLE_PREFIX), "settings": []})
        elif block.get("type") == "setting" and groups:
            groups[-1]["settings"].append(setting_entry(settings[block["key"]]))
    listed = {entry["key"] for group in groups for entry in group["settings"]}
    unlisted = sorted(set(settings) - listed)
    if unlisted:
        raise ValueError(f"settings missing from the {options_page_id} page, so from the docs: {unlisted}")
    return [group for group in groups if group["settings"]]


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_theme_data(theme_id: str) -> dict:
    path = SITE_DATA_DIR / f"{theme_id}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def publish_theme_reference(theme: dict, groups: list[dict], new_releases: list[dict]) -> Path:
    """Write the theme's settings and add [new_releases] to its history.

    [theme] needs "id", "name", "summary" and "version". A release is `{"tag", "version", "date",
    "files"}`. Each new release replaces any earlier release with the same tag, and the new ones go
    first, so the history is newest first. With none, the earlier releases are kept as they were."""
    earlier_releases = load_theme_data(theme["id"]).get("releases", [])
    new_tags = {release["tag"] for release in new_releases}
    kept_releases = [old for old in earlier_releases if old["tag"] not in new_tags]
    path = SITE_DATA_DIR / f"{theme['id']}.json"
    write_json(path, {**theme, "releases": [*new_releases, *kept_releases], "groups": groups})
    return path
