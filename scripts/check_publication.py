"""Read-only structural checks for the public research repo; not a redaction tool."""

from dataclasses import dataclass
from pathlib import Path
import ipaddress
import posixpath
import re
import subprocess
from urllib.parse import unquote, urlsplit


VERSION = re.compile(r"\b(?:working )?draft\s+v?(\d+(?:\.\d+)+)\b", re.I)
EVIDENCE = re.compile(r"^\*\*Evidence status:\*\* *([a-z, ]+) *$", re.I)
STATUSES = {"tested", "synthetic", "observed", "proposed", "unrun"}
LINK = re.compile(r"\]\(\s*(<[^>]+>|[^\s)]+)")
REF = re.compile(r"^\s{0,3}\[(?!\^)[^\]]+\]:\s*(<[^>]+>|\S+)")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
LOCAL_NETS = tuple(map(ipaddress.ip_network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
PRIVACY = (
    ("credential-like marker", re.compile(
        r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|\b(?:gh[pousr]_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16})\b"
    )),
    ("internal host marker", re.compile(r"\b[a-z0-9][a-z0-9.-]*\.(?:internal|local|lan)\b|\blocalhost(?::\d+|/)", re.I)),
    ("internal path marker", re.compile(r"(?<![\w.-])/(?:home|root|srv|workspace|mnt|var/log)/\S|\b[A-Z]:\\Users\\", re.I)),
    ("private or signed link marker", re.compile(
        r"\b(?:sites-project|sandbox)://|\bsandbox:/|chatgpt\.com/(?:library\?|space/|c/|api/library/)|[?&](?:X-Amz-Signature|X-Goog-Signature|access_token|sv)=|\b(?:sediment|file-service)://",
        re.I,
    )),
)
SCAN_SUFFIXES = {".md", ".txt", ".json", ".csv", ".svg", ".yaml", ".yml", ".py"}
# The checker defines the marker patterns. Tests intentionally contain invented matches.
FIXTURES = {"scripts/check_publication.py", "tests/test_check_publication.py"}


@dataclass(frozen=True)
class Finding:
    level: str
    path: str
    line: int
    rule: str


def privacy_rules(line):
    for name, rule in PRIVACY:
        if rule.search(line):
            yield name
    for word in IP.findall(line):
        try:
            address = ipaddress.ip_address(word)
        except ValueError:
            continue
        if any(address in network for network in LOCAL_NETS):
            yield "private IP address marker"
            break


def printable_path(path):
    if re.fullmatch(r"[A-Za-z0-9_./-]+", path) and not list(privacy_rules(path)):
        return path
    return "[filename withheld]"


def markdown_lines(body):
    """Yield visible Markdown lines, omitting fenced examples."""
    active = None
    for number, line in enumerate(body.splitlines(), 1):
        fence = FENCE.match(line)
        if fence:
            marker = fence[1]
            if active is None:
                active = marker
            elif marker[0] == active[0] and len(marker) >= len(active) and not fence[2].strip():
                active = None
            continue
        if active is None:
            yield number, line


def read_tracked(root, name):
    path = root / name
    # Refuse redirected or escaping inputs, including symlinked ancestors.
    if path.resolve() != path or not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def local_target(name, value):
    """Interpret repo-relative URL targets; never fetch an external resource."""
    value = value.strip("<>")
    u = urlsplit(value)
    if u.scheme or u.netloc or not u.path or u.path.startswith("/"):
        return None
    dest = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(u.path)))
    if dest == ".." or dest.startswith("../") or dest.startswith("/"):
        raise ValueError("escaping repo link")
    return dest


def inspect(root, tracked):
    root = root.resolve()
    files = set(tracked)
    findings = []
    md = {}
    for name in sorted(files):
        if Path(name).suffix.lower() not in SCAN_SUFFIXES or name in FIXTURES:
            continue
        try:
            body = read_tracked(root, name)
        except (OSError, UnicodeError, RuntimeError):
            body = None
        if body is None:
            findings.append(Finding("error", name, 1, "tracked text file could not be safely read"))
            continue
        for number, line in enumerate(body.splitlines(), 1):
            for rule in privacy_rules(line):
                findings.append(Finding("warning", name, number, rule))
        if Path(name).suffix.lower() == ".md":
            md[name] = body

    def error(name, line, rule):
        findings.append(Finding("error", name, line, rule))

    for name, body in md.items():
        for number, line in markdown_lines(body):
            reference = REF.match(line)
            targets = [m[1] for m in LINK.finditer(line)]
            if reference:
                targets.append(reference[1])
            for value in targets:
                try:
                    dest = local_target(name, value)
                except ValueError:
                    error(name, number, "invalid or out-of-repository link target")
                    continue
                if dest not in (None, ".") and dest not in files and not any(
                    path.startswith(dest + "/") for path in files
                ):
                    error(name, number, "missing repository-relative link target")

    index = md.get("README.md", "")
    found_heading = False
    in_papers = False
    indexed = set()
    for line_no, line in markdown_lines(index):
        if line.startswith("## "):
            in_papers = line.strip() == "## Published research"
            found_heading |= in_papers
            continue
        if not in_papers or not line.startswith("- "):
            continue
        item = LINK.search(line)
        version = VERSION.search(line)
        try:
            dest = local_target("README.md", item[1]) if item else None
        except ValueError:
            dest = None
        if not dest or dest == "README.md" or dest not in md or not version:
            error("README.md", line_no, "research entry needs a local paper and draft version")
            continue
        if dest in indexed:
            error("README.md", line_no, "duplicate paper in research index")
            continue
        indexed.add(dest)
        header = md[dest].splitlines()[:15]
        bylines = [VERSION.search(candidate) for candidate in header if " · " in candidate]
        bylines = [v[1] for v in bylines if v]
        if bylines != [version[1]]:
            error("README.md", line_no, "index draft version does not match the paper byline")
        labels = [EVIDENCE.fullmatch(candidate) for candidate in header]
        labels = [m[1] for m in labels if m]
        parts = [p.strip().lower() for p in labels[0].split(",")] if len(labels) == 1 else []
        if not parts or any(p not in STATUSES for p in parts) or len(set(parts)) != len(parts):
            error(dest, 1, "missing or invalid evidence status")
    if not found_heading or not indexed:
        error("README.md", 1, "missing or empty Published research index")
    return findings


def main():
    output = subprocess.check_output(["git", "ls-files", "-z"])
    files = [name.decode("utf-8") for name in output.split(b"\x00") if name]
    findings = inspect(Path.cwd(), files)
    for item in findings:
        # No excerpts, link destinations, or matched values enter CI logs.
        print(f"{item.level.upper()} {printable_path(item.path)}:{item.line}: {item.rule}")
    errors = sum(f.level == "error" for f in findings)
    warnings = len(findings) - errors
    print(f"Publication check: {errors} error(s), {warnings} disclosure warning(s).")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
