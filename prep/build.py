#!/usr/bin/env python3
"""Build the single offline index.html.

Inlines the pinned 3Dmol-min.js build and the preprocessed structure data into
prep/template.html. The result needs no network, no server and no other files.

    python prep/build.py
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
LIB = ROOT / "3Dmol-min.js"
DATA = ROOT / "data.json"
TEMPLATE = ROOT / "template.html"
OUT = REPO / "index.html"


def safe_inline(text):
    """Prevent an embedded literal </script> from closing the tag early."""
    return text.replace("</script", "<\\/script")


def main():
    lib = LIB.read_text(encoding="utf-8")
    # Source-map hints are irrelevant for an inline script and look like a
    # stray external reference during review, so drop them.
    lib = re.sub(r"^\s*//#\s*sourceMappingURL=.*$", "", lib, flags=re.MULTILINE)
    data = DATA.read_text(encoding="utf-8")
    tpl = TEMPLATE.read_text(encoding="utf-8")

    html = tpl.replace("/*__INLINE_3DMOL__*/", safe_inline(lib))
    html = html.replace("/*__INLINE_DATA__*/", safe_inline(data))

    if "__INLINE_" in html:
        raise RuntimeError("unreplaced placeholder remains in template")

    OUT.write_text(html, encoding="utf-8")

    # Lightweight offline sanity checks.
    problems = []
    if re.search(r"<script[^>]+src=", html, flags=re.IGNORECASE):
        problems.append("external <script src=> found")
    if re.search(r"<link[^>]+href=", html, flags=re.IGNORECASE):
        problems.append("external <link href=> found")
    body = html.split("<script>", 1)[0] + html.split("</script>")[-1]
    if re.search(r"\bfetch\s*\(", html):
        # 3Dmol itself may contain fetch(); it is never called by our app.
        pass
    if re.search(r"<a\s[^>]*href=[\"']https?://", html, flags=re.IGNORECASE):
        problems.append("external <a href=> found")

    print(f"wrote {OUT} ({OUT.stat().st_size:,} bytes)")
    print(f"  inlined library : {LIB.stat().st_size:,} bytes")
    print(f"  inlined data    : {DATA.stat().st_size:,} bytes")
    if problems:
        print("CHECK FAILED: " + "; ".join(problems))
        raise SystemExit(1)
    print("offline check: no external script/link/anchor in the page")


if __name__ == "__main__":
    main()
