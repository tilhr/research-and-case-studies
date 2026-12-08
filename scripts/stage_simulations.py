"""Validate and stage the explicit Pages allowlist; never copy directories."""
import base64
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
BASE = "https://tilhr.github.io/research-and-case-studies/"
GALLERY_LINKS = {BASE + "cooling-lab/", *NAMES[1:]}
GALLERY_OPTIONAL_LINKS = {
    "https://github.com/tilhr/research-and-case-studies",
    "https://github.com/tilhr/research-and-case-studies#runnable-examples-reliability-simulation-labs",
}
ROUTES = {"index.html": COOLING, "cooling-lab/index.html": COOLING}
ROUTES.update({f"labs/{name}": LABS / name for name in NAMES})


class OfflineLinks(HTMLParser):
    def __init__(self, allowed):
        super().__init__()
        self.allowed = allowed
        self.links = []

    def handle_starttag(self, tag, attributes):
        for key, value in attributes:
            if key in {"src", "srcset", "href", "action"}:
                if tag == "a" and key == "href" and value == "#timeline-heading":
                    continue
                assert tag == "a" and key == "href" and value in self.allowed, (tag, key)
                self.links.append(value)


def main():
    for name in NAMES:
        html = (LABS / name).read_text()
        gallery = name == NAMES[0]
        required = GALLERY_LINKS if gallery else {"index.html"}
        optional = GALLERY_OPTIONAL_LINKS if gallery else set()
        parser = OfflineLinks(required | optional)
        parser.feed(html)
        assert required <= set(parser.links) <= required | optional, name
        assert all(parser.links.count(link) == 1 for link in required), name
        assert not re.search(r"\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon)\s*\(", html), name
        scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
        assert len(scripts) == (0 if name == NAMES[0] else 1), name
        if not gallery:
            styles = re.findall(r"<style>(.*?)</style>", html, re.S)
            assert len(styles) == 1 and not re.search(r"\bstyle\s*=", html), name
            def dh(value):
                return "'sha256-" + base64.b64encode(hashlib.sha256(value.encode()).digest()).decode() + "'"
            policy = (f"default-src 'none'; script-src {dh(scripts[0])}; style-src {dh(styles[0])}; "
                      "base-uri 'none'; form-action 'none'; object-src 'none'")
            meta = '<meta http-equiv="Content-Security-Policy" content="' + policy + '">'
            assert html.count(meta) == 1 and html.index(meta) < html.index("<style>"), name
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
