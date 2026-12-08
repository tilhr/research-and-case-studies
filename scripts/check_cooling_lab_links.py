from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PAGES = "https://tilhr.github.io/research-and-case-studies/"
REPO = "https://github.com/tilhr/research-and-case-studies"
FOLDER = ROOT / "examples/cooling-lab"

class PublicLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs).get("href"))

def require(ok, message):
    if not ok:
        raise SystemExit(f"Cooling Lab continuity: {message}")

def main():
    index = (ROOT / "README.md").read_text(encoding="utf-8")
    guide = (FOLDER / "README.md").read_text(encoding="utf-8")
    html = (FOLDER / "index.html").read_text(encoding="utf-8")
    heading = re.search(r"^## Runnable example: Cooling Lab\s*$", index, re.M)
    require(heading, "missing launch section / return anchor")
    section = index[heading.end():].split("\n## ", 1)[0]
    cta = f"[**▶ Run Cooling Lab**]({PAGES})"
    screenshot = f"](examples/cooling-lab/preview.jpg)]({PAGES})"
    require(cta in section and screenshot in section and section.index(cta) < section.index(screenshot),
            "launch CTA must precede the screenshot and both must target the Pages URL")
    require(f"[**Run Cooling Lab**]({PAGES})" in index, "missing quick launch link")
    require(f"[**Open Cooling Lab in your browser**]({PAGES})" in guide and "](index.html)" in guide,
            "guide needs both the live launch and the offline file")
    image = (FOLDER / "preview.jpg").read_bytes() if (FOLDER / "preview.jpg").is_file() else b""
    require(len(image) > 1000 and image.startswith(b"\xff\xd8") and image.endswith(b"\xff\xd9"),
            "missing or invalid preview JPEG")
    parser = PublicLinks()
    parser.feed(html)
    require(parser.links == [REPO + "#runnable-example-cooling-lab", REPO + "/tree/main/examples/cooling-lab"],
            "simulator return links differ from the two approved public destinations")
    print("Cooling Lab launch URL, return anchor, and preview references verified.")

if __name__ == "__main__":
    main()
