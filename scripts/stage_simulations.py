"""Validate and stage the explicit Pages allowlist; never copy directories."""
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

COOLING = Path("examples/cooling-lab/index.html")
LABS = Path("examples/simulation-labs")
NAMES = ("index.html", "redundancy-on-paper.html", "the-clock-is-lying.html", "finish-by-dawn.html")
BASE = "https://tilhr.github.io/research-and-case-studies/"
OVERVIEW = BASE + "overview/"
SUPERPOSITION = "superposition.html"
SAME_BITS = "same-bits.html"
GALLERY_LINKS = {OVERVIEW, BASE + "cooling-lab/", "superposition/", "same-bits/", *NAMES[1:]}
LAB_STAGE_LINKS = {
    "redundancy-on-paper.html": {"#casehead", "#wirehead", "#tracehead", "#resultsHead"},
    "the-clock-is-lying.html": {"#timeline-heading", "#cal-heading", "#verdict-heading", "#log-heading"},
    "finish-by-dawn.html": {"#replay-title", "#compare-title", "#controls-title"},
}
GALLERY_OPTIONAL_LINKS = {
    "https://github.com/tilhr/research-and-case-studies",
    "https://github.com/tilhr/research-and-case-studies#runnable-examples-reliability-simulation-labs",
}
ROUTES = {"index.html": COOLING, "cooling-lab/index.html": COOLING}
ROUTES.update({f"labs/{name}": LABS / name for name in NAMES})
ROUTES["labs/superposition/index.html"] = LABS / SUPERPOSITION
ROUTES["labs/same-bits/index.html"] = LABS / SAME_BITS
RESEARCH = Path("overview/index.html")
LEGACY = Path("research/index.html")
ROUTES["overview/index.html"] = RESEARCH
ROUTES["research/index.html"] = LEGACY


# Exact historical public proof snapshots; never substitute current Reader output.
PROOF_SNAPSHOTS = {
    "before-the-alarm.pdf": (
        "5068866074f33b850af64fa05456af15e2b4ff32c4678acf991b766a0a2ad3fb", 162136,
    ),
    "evidence-before-execution.pdf": (
        "375f1380a172abb2bbc2c4b6de1dfc066d75c2a3cda62dec42f022d7e46ca6f3", 189112,
    ),
    "what-fails-beyond-the-breach.pdf": (
        "bef14f5c35c29c30ba81820396859d44ac64e9bc35bfc80efd587bf60a0cf94e", 192292,
    ),
}


def proof_snapshots():
    """Return only the three public PDFs matching their original fingerprints."""
    output = {}
    for name, (digest, size) in PROOF_SNAPSHOTS.items():
        route = f"proof-snapshots/{digest}/{name}"
        path = Path(route)
        if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
            raise ValueError(f"Missing or invalid proof snapshot: {name}")
        data = path.read_bytes()
        if not data.startswith(b"%PDF-") or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Proof snapshot fingerprint mismatch: {name}")
        output[route] = data
    return output


def validate_research_landing():
    html = RESEARCH.read_text(encoding="utf-8")
    papers = {
        "before-the-alarm.md",
        "proof-before-action.md",
        "the-current-state-of-rsa.md",
        "evidence-before-execution.md",
        "what-fails-beyond-the-breach.md",
    }
    paper_revision = "7d856f6c241eef11b33b70e2e85190915437a638"
    allowed_links = {
        f"https://github.com/tilhr/research-and-case-studies/blob/{paper_revision}/{paper}"
        for paper in papers
    } | {f"../reader/{Path(paper).stem}/" for paper in papers} | {
        "https://github.com/tilhr/research-and-case-studies#published-research",
        BASE + "labs/",
        "https://github.com/tilhr/research-and-case-studies/actions/workflows/research-publication.yml",
    }
    allowed_tags = {"html", "head", "meta", "title", "link", "style", "body", "main",
                    "header", "h1", "p", "nav", "ul", "li", "a", "section", "h2", "div", "footer", "span", "strong", "ol", "fieldset", "legend", "input", "label"}
    allowed_attributes = {"lang", "charset", "name", "content", "http-equiv", "rel", "href",
                          "aria-label", "aria-labelledby", "aria-hidden", "id", "class", "type", "checked", "for"}
    class LandingParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.links = []
            self.theme_controls = []
            self.canonical = 0

        def handle_starttag(self, tag, attrs):
            assert tag in allowed_tags, tag
            assert all(key in allowed_attributes for key, _ in attrs), tag
            data = dict(attrs)
            assert tag == "input" or not ({"checked", "type"} & data.keys())
            assert tag == "label" or "for" not in data
            if tag in {"fieldset", "legend", "input", "label"}:
                self.theme_controls.append((tag, data))
            if tag == "link":
                assert data == {"rel": "canonical", "href": OVERVIEW}
                self.canonical += 1
            elif tag == "a":
                assert data.get("href") in allowed_links
                self.links.append(data["href"])
            else:
                assert "href" not in data

    parser = LandingParser()
    parser.feed(html)
    assert parser.canonical == 1 and set(parser.links) == allowed_links and len(parser.links) == len(allowed_links)
    assert parser.theme_controls == [
        ("fieldset", {"class": "theme"}),
        ("legend", {}),
        ("input", {"type": "radio", "id": "theme-light", "name": "theme", "checked": None}),
        ("label", {"for": "theme-light"}),
        ("input", {"type": "radio", "id": "theme-dark", "name": "theme"}),
        ("label", {"for": "theme-dark"}),
    ]
    styles = re.findall(r"<style>(.*?)</style>", html, re.S)
    assert len(styles) == 1 and not re.search(r"(?:url|@import)\s*\(", styles[0], re.I)
    digest = base64.b64encode(hashlib.sha256(styles[0].encode()).digest()).decode()
    policy = ("default-src 'none'; style-src 'sha256-" + digest +
              "'; base-uri 'none'; form-action 'none'; object-src 'none'")
    meta = '<meta http-equiv="Content-Security-Policy" content="' + policy + '">'
    assert html.count(meta) == 1 and html.index(meta) < html.index("<style>")
    assert html.count('<meta name="robots" content="index, follow">') == 1
    assert html.count('<title>Research on reliable systems | Provenloom</title>') == 1
    assert html.count('<h1>Research on reliable systems</h1>') == 1
    assert html.count('<meta name="description" content="Independent research drafts and hands-on labs on systems reliability, release verification, RSA, and the limits of incident data.">') == 1
    assert '<html lang="en">' in html



def validate_legacy_redirect():
    """Require a single fixed redirect, canonical, and visible fallback."""
    class RedirectParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.tags = []

        def handle_starttag(self, tag, attrs):
            self.tags.append((tag, dict(attrs)))

    parser = RedirectParser()
    parser.feed(LEGACY.read_text(encoding="utf-8"))
    assert parser.tags == [
        ("html", {"lang": "en"}),
        ("head", {}),
        ("meta", {"charset": "utf-8"}),
        ("meta", {"name": "viewport", "content": "width=device-width, initial-scale=1"}),
        ("meta", {"http-equiv": "Content-Security-Policy",
                  "content": "default-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'"}),
        ("meta", {"name": "robots", "content": "noindex, follow"}),
        ("link", {"rel": "canonical", "href": OVERVIEW}),
        ("meta", {"http-equiv": "refresh", "content": "0; url=" + OVERVIEW}),
        ("title", {}), ("body", {}), ("main", {}), ("h1", {}), ("p", {}),
        ("a", {"href": OVERVIEW}),
    ]


class OfflineLinks(HTMLParser):
    def __init__(self, allowed, *, canonical_url):
        super().__init__()
        self.allowed = allowed
        self.canonical_url = canonical_url
        self.canonical = 0
        self.links = []
        self.ids = []

    def handle_starttag(self, tag, attributes):
        ident = dict(attributes).get("id")
        if ident:
            self.ids.append(ident)
        if tag == "link":
            assert len(attributes) == 2
            assert dict(attributes) == {"rel": "canonical", "href": self.canonical_url}
            self.canonical += 1
            return
        for key, value in attributes:
            if key in {"src", "srcset", "href", "action"}:
                assert tag == "a" and key == "href" and value in self.allowed, (tag, key)
                self.links.append(value)


def build_sitemap(content, papers):
    """Describe only the published research and canonical public lab routes."""
    paths = (
        # Cooling Lab and its duplicate project root explicitly opt out of indexing.
        "overview/index.html", "labs/index.html",
        *(f"labs/{name}" for name in NAMES[1:]),
        "labs/superposition/index.html", "labs/same-bits/index.html",
        *(f"reader/{Path(name).stem}/index.html" for name in papers),
    )
    if len(paths) != len(set(paths)):
        raise ValueError("Duplicate sitemap route")
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")

    class Indexability(HTMLParser):
        def __init__(self):
            super().__init__()
            self.canonical = []
            self.excluded = False

        def handle_starttag(self, tag, attrs):
            attrs = {key: value or "" for key, value in attrs}
            if tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
                self.canonical.append(attrs.get("href", ""))
            if tag == "meta":
                name = attrs.get("name", "").lower()
                directives = re.split(r"[,\s]+", attrs.get("content", "").lower())
                self.excluded |= (
                    attrs.get("http-equiv", "").lower() == "refresh"
                    or (name in {"robots", "googlebot", "bingbot"}
                        and bool({"noindex", "none"}.intersection(directives)))
                )

    for path in paths:
        url = BASE + path.removesuffix("index.html")
        parser = Indexability()
        parser.feed(content[path].decode("utf-8"))
        parser.close()
        if parser.excluded or (parser.canonical and parser.canonical != [url]):
            raise ValueError(f"Sitemap route is not canonical and indexable: {path}")
        ET.SubElement(ET.SubElement(root, "url"), "loc").text = url
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def stage_artifact(out, content):
    """Make the finished allowlist visible only after every file was written."""
    if out.exists() or out.is_symlink():
        raise FileExistsError(f'{out} already exists; choose a fresh staging destination')
    if not content:
        raise ValueError('Refusing to stage an empty artifact')
    for route in content:
        parts = route.split('/')
        if any(part in ('', '.', '..') for part in parts) or '\\' in route or '\x00' in route:
            raise ValueError('Invalid output route')
    hashes = {}
    with TemporaryDirectory(dir=out.parent, prefix='.pages-stage-') as temp:
        artifact = Path(temp) / 'artifact'
        artifact.mkdir()
        for route, data in content.items():
            target = artifact / route
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            hashes[route] = hashlib.sha256(data).hexdigest()
        if {p.relative_to(artifact).as_posix() for p in artifact.rglob('*') if p.is_file()} != set(content):
            raise ValueError('Staged files differ from the allowlist')
        if out.exists() or out.is_symlink():
            raise FileExistsError(f'{out} appeared during staging')
        artifact.rename(out)
    return hashes


def main():
    validate_research_landing()
    validate_legacy_redirect()
    # Entries stay standalone; fail if a page's shared UI tokens drift.
    def shared_skin(source):
        return re.findall(r"/\* PROVENLOOM LABS / interface tokens and shared shell \*/.*?/\* END PROVENLOOM LABS \*/",
                          source.read_text(encoding="utf-8"), re.S)

    expected_skin = shared_skin(LABS / NAMES[0])
    assert len(expected_skin) == 1
    for page in (COOLING, *(LABS / name for name in NAMES[1:])):
        assert shared_skin(page) == expected_skin, page
    lab_canonicals = {source.name: BASE + route.removesuffix("index.html")
                      for route, source in ROUTES.items() if source.parent == LABS}
    for name in (*NAMES, SUPERPOSITION, SAME_BITS):
        html = (LABS / name).read_text()
        gallery = name == NAMES[0]
        required = (GALLERY_LINKS if gallery else {"../"} if name in (SUPERPOSITION, SAME_BITS)
                    else {"./", *LAB_STAGE_LINKS[name]})
        optional = GALLERY_OPTIONAL_LINKS if gallery else set()
        parser = OfflineLinks(required | optional, canonical_url=lab_canonicals[name])
        parser.feed(html)
        assert parser.canonical == 1, name
        assert required <= set(parser.links) <= required | optional, name
        assert all(parser.links.count(link) == 1 for link in required), name
        assert all(parser.ids.count(link[1:]) == 1
                   for link in required if link.startswith("#")), name
        assert not re.search(r"\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon)\s*\(", html), name
        scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
        assert len(scripts) == (0 if name == NAMES[0] else 1), name
        if gallery:
            assert html.count('<title>Engineering Challenges | Provenloom</title>') == 1
            assert html.count('<meta name="description" content="Run six browser-based engineering experiments on cooling, redundancy, clock drift, deadlines, and quantum measurement. No account required.">') == 1
            styles = re.findall(r"<style>(.*?)</style>", html, re.S)
            assert len(styles) == 1 and not re.search(r"\bstyle\s*=", html), name
            digest = base64.b64encode(hashlib.sha256(styles[0].encode()).digest()).decode()
            policy = ("default-src 'none'; style-src 'sha256-" + digest +
                      "'; base-uri 'none'; form-action 'none'")
            meta = '<meta http-equiv="Content-Security-Policy" content="' + policy + '">'
            assert html.count(meta) == 1 and html.index(meta) < html.index("<style>")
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
        spec = importlib.util.spec_from_file_location(
            "build_reader", Path(__file__).resolve().parent / "paper-reader/build_reader.py")
        reader = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reader)
        generated = reader.reader_routes(audio=True, pdf=True)
        assert not (set(ROUTES) & set(generated))
        content = {route: source.read_bytes() for route, source in ROUTES.items()} | generated
        content["sitemap.xml"] = build_sitemap(content, reader.PAPERS)
        content.update(proof_snapshots())
        # Exact user-approved public Google Search Console file; not a sitemap URL.
        verification_path = "google84c514339ee4e9e6.html"
        verification = Path(verification_path).read_bytes()
        if hashlib.sha256(verification).hexdigest() != "f33f3ba31c3d911c552670acd94faae1ea937b49d86bc9003792a68092d0864b":
            raise ValueError("Google Search Console verification file fingerprint mismatch")
        content[verification_path] = verification
        hashes = stage_artifact(out, content)
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
                print("hashes=" + json.dumps(hashes, separators=(",", ":")), file=fh)
    print("Verified the six offline simulation files and their link targets.")


if __name__ == "__main__":
    main()
