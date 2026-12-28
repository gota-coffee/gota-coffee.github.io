#!/usr/bin/env python3
"""Refresh inline CSP hashes and version the offline shell after changes."""
from pathlib import Path
import base64
import hashlib
import json
import re

root = Path(__file__).resolve().parents[1]
html = root / "index.html"
text = html.read_text(encoding="utf-8")
hashes = [
    "'sha256-" + base64.b64encode(hashlib.sha256(body.encode()).digest()).decode() + "'"
    for body in re.findall(r"<script>(.*?)</script>", text, flags=re.S)
]
if not hashes:
    raise SystemExit("No se encontraron scripts inline")
text, count = re.subn(r"(?<=script-src )[^;]+", " ".join(hashes), text, count=1)
if count != 1:
    raise SystemExit("No se encontró script-src")
html.write_text(text, encoding="utf-8")

paths = [
    "index.html", "manifest.webmanifest", "favicon.svg", "favicon-32.png",
    "apple-touch-icon.png", "og-image.png",
]
paths += sorted(str(p.relative_to(root)) for p in (root / "assets").rglob("*")
                if p.is_file() and p.suffix in {".woff2", ".css", ".png"})
digest = hashlib.sha256()
sw = root / "sw.js"
source = sw.read_text(encoding="utf-8")
# Include worker logic in the hash, ignoring generated settings.
template = re.sub(r"const VERSION = .*?; // generated", "const VERSION = ''; // generated", source)
template = re.sub(r"const PRECACHE = .*?; // generated", "const PRECACHE = []; // generated", template)
digest.update(template.encode())
for name in paths:
    digest.update(name.encode() + b"\0" + (root / name).read_bytes())
version = digest.hexdigest()[:16]
source = re.sub(r"const VERSION = .*?; // generated", f"const VERSION = '{version}'; // generated", source)
source = re.sub(r"const PRECACHE = .*?; // generated", lambda _: "const PRECACHE = " + json.dumps(paths) + "; // generated", source)
sw.write_text(source, encoding="utf-8")
print(f"Gota PWA {version}: {len(paths)} archivos offline.")
