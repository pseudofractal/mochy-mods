"""Transforms for a manifest's `pages`, run after templating and before validation.

Mochy reads a page block's layout fields once, as fixed values, and shows or hides a block by a
single `when` condition. These turn settings that change a layout into blocks Mochy can show.
"""

PAGE_CARD_TYPES = ("card", "box", "panel")


def setting_condition(key: str, value: str) -> str:
    """The `when` that holds while setting [key] is [value]; toggles read as the bare key or its negation."""
    if value == "true":
        return key
    if value == "false":
        return f"!{key}"
    return f"{key}={value}"


def vary_block(block: dict) -> dict:
    """A block whose "vary" names a setting becomes one column holding a copy of it per setting value,
    each with that value's fields laid over it and shown only while the setting has that value.

    "vary" is one axis or a list of them, outermost first:
    `{"setting": "headerCover", "values": {"small": {"height": 140}, "hidden": null}}`.
    A value mapped to null shows nothing. Each axis adds a level of nesting, and Mochy drops
    containers at depth 3, so a block inside other containers can take fewer axes.

    The copies share one column because Mochy puts a gap after every page block, a hidden one too,
    but none between a column's children. The block's own `when` moves onto that column.
    [block] itself is not changed."""
    fields = {key: value for key, value in block.items() if key not in ("vary", "when")}
    axes = block["vary"]
    axes = axes if isinstance(axes, list) else [axes]
    outer_condition = block.get("when")

    def expand(template: dict, remaining: list[dict]) -> dict:
        if not remaining:
            return template
        axis, rest = remaining[0], remaining[1:]
        variants = []
        for value, fields in axis["values"].items():
            if fields is None:
                continue
            variant = expand({**template, **fields}, rest)
            variant["when"] = setting_condition(axis["setting"], value)
            variants.append(variant)
        return {"type": "column", "gap": 0, "blocks": variants}

    column = expand(fields, axes)
    if outer_condition is not None:
        column["when"] = outer_condition
    return column


def expand_variants(blocks: list[dict]) -> list[dict]:
    """[blocks] with every "vary" block, at any depth, expanded by `vary_block`. [blocks] is not changed."""
    expanded = []
    for block in blocks:
        if "blocks" in block:
            block = {**block, "blocks": expand_variants(block["blocks"])}
        expanded.append(vary_block(block) if "vary" in block else block)
    return expanded


def balance_card_spacing(blocks: list[dict]) -> None:
    """Mochy puts its block gap after every block in a card, the last one too, so a card's content
    sits high. An empty space first adds the same gap above, which centres it. Changes [blocks] in place."""
    for block in blocks:
        if block.get("type") in PAGE_CARD_TYPES:
            block["blocks"].insert(0, {"type": "space", "size": 0})
        balance_card_spacing(block.get("blocks", []))


def page_images(blocks: list[dict]) -> list[str]:
    """Paths of the images that image blocks in [blocks] show, at any depth."""
    images = []
    for block in blocks:
        if block.get("type") == "image":
            images.append(block["image"])
        images += page_images(block.get("blocks", []))
    return images
