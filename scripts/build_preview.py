"""Build the bilingual offline preview using only the Python standard library."""
import argparse
from base64 import b64encode
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def data(path, mime):
    content = b64encode((ROOT / path).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{content}"


def render(filename):
    html = (ROOT / filename).read_text("utf8")
    css = (ROOT / "style.css").read_text("utf8")
    js = (ROOT / "preview.js").read_text("utf8")
    html = html.replace('<link rel="stylesheet" href="style.css">', f"<style>{css}</style>")
    html = html.replace('<script defer src="preview.js"></script>', "")
    html = html.replace("</body>", f"<script>{js}</script>\n</body>")
    html = re.sub(r' srcset="[^"]+" sizes="[^"]+"', "", html)
    html = html.replace("assets/mark.svg", data("assets/mark.svg", "image/svg+xml"))
    html = html.replace("assets/storybook-1920.webp", data("assets/storybook-1920.webp", "image/webp"))
    # Edge opens local file links in place. Data URLs with explicit filenames
    # keep the sample and script downloads inside the same offline page.
    url = "https://github.com/ShindaiAlice/git-weekcard/releases/latest/download/git_weekcard.py"
    html = html.replace(f'href="{url}"', 'download="git_weekcard.py" href="' +
                        data("git_weekcard.py", "application/octet-stream") + '"')
    for item in set(re.findall(r'"examples/([\w.-]+\.(?:svg|md))"', html)):
        path = "examples/" + item
        mime = "image/svg+xml" if item.endswith(".svg") else "text/markdown"
        html = html.replace(f'href="{path}" download', f'href="{path}" download="{item}"')
        html = html.replace(f'"{path}"', '"' + data(path, mime) + '"')
    if re.search(r'(?:src|srcset)="(?!data:)|(?:assets|examples)/|rel="stylesheet"', html):
        raise ValueError(f"External resource left in {filename}")
    return html


def build(output):
    pages = {name: render(name) for name in ("index.html", "zh.html")}
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name, page in pages.items():
            archive.writestr(name, page)
        for name in ("git_weekcard.py", "LICENSE", "docs/ARTWORK.md"):
            archive.write(ROOT / name, name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Destination ZIP file")
    build(parser.parse_args().archive)
