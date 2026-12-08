"""Validate and stage the explicit Pages allowlist; never copy directories."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from html.parser import HTMLParser

COOLING = Path("examples/cooling-lab/index.html")
LABS = Path("examples/simulation-labs")
NAMES = ("index.html", "redundancy-on-paper.html", "the-clock-is-lying.html", "finish-by-dawn.html")
ROUTES = {"index.html": COOLING, "cooling-lab/index.html": COOLING}
ROUTES.update({f"labs/{name}": LABS / name for name in NAMES})


class OfflineLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attributes):
        for key, value in attributes:
            if key in {"src", "srcset", "href", "action"}:
                if tag == "a" and key == "href" and value == "#timeline-heading":
                    continue
                assert tag == "a" and key == "href" and value in NAMES, (tag, key)
                self.links.append(value)


def main():
    for name in NAMES:
        html = (LABS / name).read_text()
        parser = OfflineLinks()
        parser.feed(html)
        assert set(parser.links) == set(NAMES[1:] if name == NAMES[0] else NAMES[:1]), name
        assert not re.search(r"\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon)\s*\(", html), name
        scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
        assert len(scripts) == (0 if name == NAMES[0] else 1), name
        for script in scripts:
            subprocess.run(["node", "--check", "-"], input=script, text=True, check=True)
    if sys.argv[1:] == ["stage"]:
        out = Path("_pages")
        out.mkdir(exist_ok=False)
        hashes = {}
        for route, source in ROUTES.items():
            target = out / route
            target.parent.mkdir(parents=True, exist_ok=True)
            data = source.read_bytes()
            target.write_bytes(data)
            hashes[route] = hashlib.sha256(data).hexdigest()
        assert {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()} == set(ROUTES)
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
                print("hashes=" + json.dumps(hashes, separators=(",", ":")), file=fh)
    print("Verified the four offline simulation files and their link targets.")


if __name__ == "__main__":
    main()
