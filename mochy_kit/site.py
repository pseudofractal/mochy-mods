"""Generates the GitHub Pages site in `docs/` from the data each theme build writes to `site-data/`.

Pages: `/` (index), `/downloads/` (release files), `/theme/` (list), `/theme/<id>/` (overview with the
pictures in `themes/<id>/media/`) and `/theme/<id>/docs/` (searchable settings). Everything in `docs/`
is generated and overwritten, so change the generator, `site_assets/` or the theme sources instead.

Download links need the repository URL: set `repository` under `[tool.mochy-mods]` in pyproject.toml.
Without it the pages still show the files and their checksums, but not links to them.
"""

import html
import json
import shutil
import tomllib
from pathlib import Path

from mochy_kit.reference import REPO_ROOT, SITE_DATA_DIR

SITE_NAME = "mochy-mods"
DOCS_DIR = REPO_ROOT / "docs"
THEME_SOURCE_DIR = REPO_ROOT / "themes"
ASSETS_SOURCE_DIR = Path(__file__).resolve().parent / "site_assets"
PROJECT_FILE = REPO_ROOT / "pyproject.toml"
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp", ".gif")
BYTES_PER_MB = 1_000_000


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def load_themes() -> list[dict]:
    """Every theme's data from `site-data/themes/`, by name."""
    themes = [json.loads(path.read_text(encoding="utf-8")) for path in SITE_DATA_DIR.glob("*.json")]
    return sorted(themes, key=lambda theme: theme["name"].lower())


def repository_url() -> str | None:
    project = tomllib.loads(PROJECT_FILE.read_text(encoding="utf-8"))
    url = project.get("tool", {}).get("mochy-mods", {}).get("repository")
    return url.rstrip("/") if url else None


def page_html(title: str, body: str, depth: int, body_attributes: str = "", scripts: tuple[str, ...] = ()) -> str:
    """A full page. [depth] is how many folders below `docs/` it sits in, so links reach the shared
    assets and the other pages whether the site is served from `/` or from `/<repository>/`."""
    root = "../" * depth or "./"
    script_tags = "".join(f'<script src="{root}assets/{name}" defer></script>\n' for name in scripts)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="stylesheet" href="{root}assets/style.css">
</head>
<body{body_attributes}>
<main>
<header class="site">
<a class="brand" href="{root}">~/{SITE_NAME}</a>
<nav><a href="{root}theme/">theme</a> <a href="{root}downloads/">downloads</a></nav>
</header>
{body}
</main>
{script_tags}</body>
</html>
"""


def write_page(relative_path: str, title: str, body: str, **options: str | tuple[str, ...]) -> None:
    path = DOCS_DIR / relative_path
    depth = len(Path(relative_path).parts) - 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page_html(title, body, depth, **options), encoding="utf-8")


def theme_cards(themes: list[dict], root: str) -> str:
    cards = "".join(
        f'<a class="card" href="{root}theme/{esc(theme["id"])}/"><h3>{esc(theme["name"])}</h3>'
        f'<p>{esc(theme["summary"])}</p><span class="small">v{esc(theme["version"])}</span></a>'
        for theme in themes
    )
    return f'<div class="cards">{cards}</div>' if cards else '<p class="muted">No themes yet.</p>'


def index_body(themes: list[dict]) -> str:
    return f"""<h1>~/{SITE_NAME}</h1>
<p class="muted">Mods for Mochy Music.</p>
<h2>theme</h2>
{theme_cards(themes, "./")}
<h2>downloads</h2>
<p><a href="./downloads/">[ release files and checksums ]</a></p>"""


def theme_list_body(themes: list[dict]) -> str:
    return f"""<h1>~/theme</h1>
<p class="muted">Themes for Mochy Music.</p>
{theme_cards(themes, "../")}"""


def download_rows(files: list[dict], release_url: str | None) -> str:
    rows = []
    for item in files:
        name = esc(item["file"])
        if release_url:
            name = f'<a href="{esc(release_url)}/{esc(item["file"])}">{name}</a>'
        size = f"{item['bytes'] / BYTES_PER_MB:.1f} MB"
        rows.append(
            f"<tr><td>{esc(item['flavour'])}</td><td>{name}</td><td>{size}</td>"
            f'<td><code title="sha256">{esc(item["sha256"])}</code></td></tr>'
        )
    return (
        "<table><thead><tr><th>flavour</th><th>file</th><th>size</th><th>sha256</th></tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table>"
    )


def release_section(release: dict, repo: str | None) -> str:
    tag = release["tag"]
    date_label = f'<span class="small">{esc(release["date"])}</span>'
    if repo is None:
        return f"<article><header><h3>{esc(tag)}</h3>{date_label}</header>{download_rows(release['files'], None)}</article>"
    tag_url = f"{repo}/releases/tag/{tag}"
    release_url = f"{repo}/releases/download/{tag}"
    copy_button = f'<button class="copy" type="button" data-copy="{esc(tag_url)}">[ copy link ]</button>'
    return (
        f'<article><header><h3><a href="{esc(tag_url)}">{tag}</a></h3>{date_label}{copy_button}</header>'
        f"{download_rows(release['files'], release_url)}</article>"
    )


def downloads_body(themes: list[dict], repo: str | None) -> str:
    sections = []
    for theme in themes:
        releases = "".join(release_section(release, repo) for release in theme.get("releases", []))
        if releases:
            sections.append(f'<h2><a href="../theme/{esc(theme["id"])}/">{esc(theme["name"])}</a></h2>{releases}')
    body = "".join(sections) or '<p class="muted">No releases yet.</p>'
    note = (
        ""
        if repo
        else '<p class="small">Links to the release files need <code>repository</code> under '
        "<code>[tool.mochy-mods]</code> in pyproject.toml.</p>"
    )
    return f"""<h1>~/downloads</h1>
<p class="muted">Download a zip and add it in Mochy: Settings → Modules → Add a module → Add from a file.</p>
{note}{body}"""


def media_images(theme_id: str) -> list[Path]:
    media_dir = THEME_SOURCE_DIR / theme_id / "media"
    if not media_dir.is_dir():
        return []
    return sorted(path for path in media_dir.iterdir() if path.suffix.lower() in IMAGE_SUFFIXES)


def copy_media(theme_id: str) -> None:
    media_dir = THEME_SOURCE_DIR / theme_id / "media"
    if media_dir.is_dir():
        shutil.copytree(media_dir, DOCS_DIR / "theme" / theme_id / "media", dirs_exist_ok=True)


def theme_body(theme: dict) -> str:
    images = media_images(theme["id"])
    if images:
        figures = "".join(
            f'<figure><img src="media/{esc(path.name)}" alt="{esc(path.stem)}"></figure>' for path in images
        )
        gallery = f'<h2>screenshots</h2><div class="gallery">{figures}</div>'
    else:
        gallery = '<h2>screenshots</h2><p class="muted">No screenshots yet.</p>'
    return f"""<h1>{esc(theme["name"])}</h1>
<p>{esc(theme["summary"])}</p>
<p class="small">v{esc(theme["version"])}</p>
<p class="links"><a href="docs/">[ settings ]</a><a href="../../downloads/">[ downloads ]</a></p>
{gallery}
{credits_section(theme.get("credits", []))}"""


def credits_section(credits: list[str]) -> str:
    if not credits:
        return ""
    items = "".join(f"<li>{esc(credit)}</li>" for credit in credits)
    return f"<h2>inspired by</h2><ul>{items}</ul>"


def theme_docs_body(theme: dict) -> str:
    groups_json = json.dumps(theme["groups"], ensure_ascii=False).replace("</", "<\\/")
    return f"""<h1>~/.config/{esc(theme["id"])}</h1>
<p class="muted">Every setting in {esc(theme["name"])}. Change them in Mochy under Settings → Modules, or from the theme's options page.</p>
<div class="search">
<span>/</span>
<input id="query" type="search" placeholder="grep settings..." aria-label="Search settings" autocomplete="off" spellcheck="false">
<span id="count" class="small"></span>
<button id="fold" type="button"></button>
</div>
<div id="results"></div>
<script id="settings-data" type="application/json">{groups_json}</script>"""


def write_assets() -> None:
    shutil.copytree(
        ASSETS_SOURCE_DIR, DOCS_DIR / "assets", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__")
    )


def build_site() -> int:
    """Write every page of the site into `docs/`. Returns the number of pages written."""
    themes = load_themes()
    repo = repository_url()
    if repo is None:
        print("no [tool.mochy-mods] repository in pyproject.toml: download links are plain text")
    write_assets()
    write_page("index.html", SITE_NAME, index_body(themes))
    write_page("theme/index.html", f"themes · {SITE_NAME}", theme_list_body(themes))
    write_page(
        "downloads/index.html", f"downloads · {SITE_NAME}", downloads_body(themes, repo), scripts=("downloads.js",)
    )
    pages = 3
    for theme in themes:
        copy_media(theme["id"])
        write_page(f"theme/{theme['id']}/index.html", f"{theme['name']} · {SITE_NAME}", theme_body(theme))
        write_page(
            f"theme/{theme['id']}/docs/index.html",
            f"{theme['name']} settings · {SITE_NAME}",
            theme_docs_body(theme),
            body_attributes=f' data-theme="{esc(theme["id"])}"',
            scripts=("settings.js",),
        )
        pages += 2
    return pages


def main() -> int:
    print(f"wrote {build_site()} pages to {DOCS_DIR.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
