from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PAGES = "https://tilhr.github.io/research-and-case-studies/"
REPO = "https://github.com/tilhr/research-and-case-studies"
FOLDER = ROOT / "examples/cooling-lab"
LAB_ROUTES = {
    "Cooling Lab": "cooling-lab/",
    "Redundancy on Paper": "labs/redundancy-on-paper.html",
    "The Clock Is Lying": "labs/the-clock-is-lying.html",
    "Finish by Dawn": "labs/finish-by-dawn.html",
}


class PublicLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "a":
            self.links.append(data.get("href"))
        if data.get("id"):
            self.ids.append(data["id"])


def require(ok, message):
    if not ok:
        raise SystemExit(f"Simulation continuity: {message}")


def main():
    index = (ROOT / "README.md").read_text(encoding="utf-8")
    guide = (FOLDER / "README.md").read_text(encoding="utf-8")
    html = (FOLDER / "index.html").read_text(encoding="utf-8")
    require("runnable-example-cooling-lab" in index or
            re.search(r"^#{2,3} Runnable example: Cooling Lab\s*$", index, re.M),
            "missing legacy Cooling Lab return anchor")
    for title, route in LAB_ROUTES.items():
        heading = f"### Runnable example: {title}\n"
        require(index.count(heading) == 1, f"missing or repeated peer section: {title}")
        section = index.split(heading, 1)[1].split("\n##", 1)[0]
        require(section.count(f"[**Run simulation**]({PAGES}{route})") == 1, f"missing peer launch: {title}")
    require(f"]({PAGES}labs/)" in index, "missing gallery entry point")
    require(f"[**Open Cooling Lab in your browser**]({PAGES}cooling-lab/)" in guide and "](index.html)" in guide,
            "guide needs both the canonical launch URL and the offline file")
    parser = PublicLinks()
    parser.feed(html)
    expected = {PAGES + "labs/", REPO + "#runnable-example-cooling-lab", REPO + "/tree/main/examples/cooling-lab"}
    stages = {"#heat-pulse", "#compare-controllers", "#cooling-tune", "#sweep-heading"}
    expected |= stages
    require(all(parser.ids.count(link[1:]) == 1 for link in stages), "Cooling Lab stage links need unique targets")
    require(len(parser.links) == len(expected) and set(parser.links) == expected,
            "Cooling Lab links must target the gallery, existing repository anchor, and methods")
    print("Verified equal research index links and Cooling Lab return paths.")


if __name__ == "__main__":
    main()
