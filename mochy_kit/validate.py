"""Checks a rendered manifest against what Mochy's parsers accept, so mistakes show up on the
computer instead of as a silently missing block on the phone. Mochy never errors on these: it
drops the block, ignores the condition or clamps the value. Limits and names come from
app/src/main/kotlin/com/mochyy/mochymusic/modules/skin/*Parser.kt (Mochy 10.2.0).
"""

import re

# Conditions Mochy itself provides (SkinAnimationParser / player state), written with a leading "@".
BUILT_IN_CONDITIONS = {
    "about",
    "hasNext",
    "hasPrev",
    "landscape",
    "liked",
    "lossless",
    "lyrics",
    "next",
    "paused",
    "playing",
    "prev",
    "previous",
    "repeat",
    "repeatOne",
    "shuffle",
    "singing",
}
MAX_HEADER_BLOCKS = 8
MAX_PLAYER_LIST_BLOCKS = 40
MAX_CUSTOMISE_SETTINGS = 12
MAX_PAGES = 20
MAX_PAGE_BLOCKS = 120
MAX_PAGE_DEPTH = 3
MAX_PAGE_ROW_BLOCKS = 6
MAX_STARTUP_LINES = 12
MAX_STARTUP_LINE_LENGTH = 48
MAX_TEXT_LENGTH = 200
CONDITION_SPLIT = re.compile(r"!=|=")
KEYFRAMES_REFERENCE = re.compile(r'"keyframes": "(\w+)"')
SETTING_PLACEHOLDER = re.compile(r"\{\$(\w+)\}")


def _setting_key_of(condition: str) -> str:
    return CONDITION_SPLIT.split(condition.lstrip("!"), maxsplit=1)[0].strip()


def _walk(node, path: str, visit) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            visit(key, value, f"{path}.{key}")
            _walk(value, f"{path}.{key}", visit)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            _walk(value, f"{path}[{index}]", visit)


def _check_references(manifest: dict, setting_keys: set[str], problems: list[str]) -> None:
    def visit(key, value, path):
        if key == "when" and isinstance(value, str):
            condition_key = _setting_key_of(value)
            if condition_key.startswith("@"):
                if condition_key[1:] not in BUILT_IN_CONDITIONS:
                    problems.append(f"{path}: unknown built-in condition {value!r}")
            elif condition_key not in setting_keys:
                problems.append(f"{path}: condition {value!r} names no setting")
        if isinstance(value, str) and value.startswith("$"):
            referenced = value[1:].split("|", 1)[0]
            if referenced not in setting_keys:
                problems.append(f"{path}: {value!r} names no setting")
        if isinstance(value, str):
            for referenced in SETTING_PLACEHOLDER.findall(value):
                if referenced not in setting_keys:
                    problems.append(f"{path}: placeholder {{${referenced}}} names no setting")
        if key == "text" and isinstance(value, str) and len(value) > MAX_TEXT_LENGTH and ".pages" not in path:
            problems.append(f"{path}: text over {MAX_TEXT_LENGTH} characters is cut off")

    _walk(manifest, "$", visit)


def _check_keyframes(scope_name: str, scope: dict, problems: list[str]) -> None:
    defined = set(scope.get("keyframes", {}))
    blocks_text = str({k: v for k, v in scope.items() if k != "keyframes"}).replace("'", '"')
    for used in KEYFRAMES_REFERENCE.findall(blocks_text):
        if used not in defined:
            problems.append(f"{scope_name}: keyframes {used!r} are used but not defined")


def _deepest_container(blocks: list[dict], depth: int = 0) -> int:
    """The depth of the most deeply nested container, counting the page's own blocks as depth 0 the
    way SkinParser does; a container at MAX_PAGE_DEPTH or deeper is dropped. -1 when there is none."""
    containers = [block for block in blocks if "blocks" in block]
    nested = [max(depth, _deepest_container(block["blocks"], depth + 1)) for block in containers]
    return max([-1, *nested])


def _check_pages(manifest: dict, problems: list[str]) -> None:
    pages = manifest.get("pages", [])
    if len(pages) > MAX_PAGES:
        problems.append(f"pages: {len(pages)} pages, Mochy keeps {MAX_PAGES}")
    page_ids = {page["id"] for page in pages}
    for page in pages:
        if len(page["blocks"]) > MAX_PAGE_BLOCKS:
            problems.append(f"page {page['id']}: over {MAX_PAGE_BLOCKS} blocks")
        if _deepest_container(page["blocks"]) >= MAX_PAGE_DEPTH:
            problems.append(f"page {page['id']}: nested deeper than {MAX_PAGE_DEPTH}, inner blocks are dropped")

        def visit(key, value, path, page_id=page["id"]):
            if (
                isinstance(value, dict)
                and value.get("type") == "row"
                and len(value.get("blocks", [])) > MAX_PAGE_ROW_BLOCKS
            ):
                problems.append(f"page {page_id}{path}: row over {MAX_PAGE_ROW_BLOCKS} blocks")

        _walk(page["blocks"], "", visit)
    for action in manifest.get("actions", []):
        target = action.get("sheetPage") or action.get("page")
        if target and target not in page_ids:
            problems.append(f"action {action.get('title')!r} opens missing page {target!r}")


def _check_player_lists(scope_name: str, node, problems: list[str], path: str = "") -> None:
    """Mochy keeps the first 40 blocks of any one list in a player, lock screen or mini player."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("blocks", "header") and isinstance(value, list) and len(value) > MAX_PLAYER_LIST_BLOCKS:
                problems.append(f"{scope_name}{path}.{key}: {len(value)} blocks, Mochy keeps {MAX_PLAYER_LIST_BLOCKS}")
            _check_player_lists(scope_name, value, problems, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            _check_player_lists(scope_name, value, problems, f"{path}[{index}]")


def validate_manifest(manifest: dict) -> list[str]:
    """Every problem found, as readable lines; empty when the manifest is clean."""
    problems: list[str] = []
    setting_keys = {setting["key"] for setting in manifest.get("settings", [])}
    _check_references(manifest, setting_keys, problems)

    player = manifest.get("player", {})
    if len(player.get("header", [])) > MAX_HEADER_BLOCKS:
        problems.append(f"player.header: over {MAX_HEADER_BLOCKS} blocks")
    customise = player.get("customise", {}).get("settings", [])
    if len(customise) > MAX_CUSTOMISE_SETTINGS:
        problems.append(f"player.customise: over {MAX_CUSTOMISE_SETTINGS} settings")
    problems += [f"player.customise: {key!r} names no setting" for key in customise if key not in setting_keys]

    for scope_name in ("player", "lockScreen", "mini"):
        _check_player_lists(scope_name, manifest.get(scope_name, {}), problems)

    for scope_name in ("player", "lockScreen", "mini", "bar"):
        if scope_name in manifest:
            _check_keyframes(scope_name, manifest[scope_name], problems)

    startup_lines = manifest.get("theme", {}).get("startup", {}).get("lines", [])
    if len(startup_lines) > MAX_STARTUP_LINES:
        problems.append(f"theme.startup: over {MAX_STARTUP_LINES} lines")
    problems += [
        f"theme.startup: line over {MAX_STARTUP_LINE_LENGTH} characters: {line!r}"
        for line in startup_lines
        if len(line) > MAX_STARTUP_LINE_LENGTH
    ]

    _check_pages(manifest, problems)
    return problems
