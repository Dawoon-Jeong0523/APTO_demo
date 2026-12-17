#!/usr/bin/env python3
"""Build the offline APTO workshop page, optionally with a one-file ZIP.

Run python3 -B websrc/build.py [--output path/to/index.html] [--zip path/to/demo.zip].
The parent directories must exist. No package installs or network access are needed.
"""
import argparse
from html.parser import HTMLParser
from io import BytesIO
import os
from pathlib import Path
import re
import stat
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_STORED

SRC = Path(__file__).resolve().parent
DEFAULT = SRC.parent / "index.html"
PARTS = (("/*STYLE*/", "studio.css", "style"),
         ("/*TRADE*/", "trade.js", "script"),
         ("/*DATA*/", "data.js", "script"),
         ("/*STUDIO*/", "studio.js", "script"))
STAMP = b"APTO offline workshop build v1"
TRAILER = b"<!-- " + STAMP + b" -->\n"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read_part(name):
    path = SRC / name
    check(not path.is_symlink() and path.is_file(), f"Expected regular input {name}")
    value = path.read_text(encoding="utf-8-sig")
    check(value.strip() and "\0" not in value, f"Empty or invalid source {name}")
    return value


class PageAudit(HTMLParser):
    """Require inline resources. Ordinary citation hyperlinks are allowed."""
    def handle_starttag(self, tag, attrs):
        check(tag not in {"iframe", "frame", "base", "object", "embed", "form"},
              f"Forbidden element <{tag}>")
        values = dict(attrs)
        if tag == "meta":
            check((values.get("http-equiv") or "").lower() != "refresh", "No redirects")
        for key, val in attrs:
            url = (val or "").strip().lower()
            if key in {"srcset", "imagesrcset", "ping", "action", "formaction", "srcdoc"}:
                raise ValueError(f"Unsupported attribute {key}")
            if key in {"src", "poster", "href", "xlink:href", "background"}:
                if key == "href" and tag == "a" and url.startswith("https://"):
                    continue
                check(url.startswith(("data:image/", "data:font/", "#")),
                      f"External or relative resource on <{tag}>")
                check(tag != "script", "Scripts must be inline")


# Guardrails for known source files. These are not a JavaScript sandbox or a
# substitute for reviewing the release contents and testing it without a network.
def audit(page):
    rules = [
        (r"/\*\s*[A-Z][A-Z_0-9]+\s*\*/|\{\{\s*[A-Z_]+\s*\}\}", "Unresolved placeholder"),
        (r"/(?:project/jevans|workspace|home|mnt/data|Users|scratch)/|file:/+|[A-Za-z]:\\Users\\",
         "Internal path"),
        (r"\b(?:PRESEEN_API_KEY|pre_[a-z0-9_-]{16,}|sk-[a-z0-9_-]{16,}|gh[pousr]_[a-z0-9_]{16,})\b"
         r"|-----BEGIN [^\r\n]*PRIVATE KEY|\bBearer\s+[a-z0-9._~-]{8,}", "Credential marker"),
        (r"\b(?:fetch|sendBeacon|importScripts|import|require|WebSocket|WebTransport|"
         r"EventSource|Worker|SharedWorker|XMLHttpRequest)\s*\("
         r"|\bimport\s+(?:[\w*{].*?\s+from\s+)?['\"]|@import\b", "Runtime loader"),
        (r"\burl\s*\((?!\s*['\"]?(?:data:(?:image|font)/|#))", "External CSS resource"),
        (r"\b(?:src|poster|srcset)\s*=\s*['\"](?!data:(?:image|font)/|#)", "Non-inline resource"),
    ]
    for pattern, reason in rules:
        flags = 0 if reason == "Unresolved placeholder" else re.IGNORECASE
        check(not re.search(pattern, page, flags), reason)
    parser = PageAudit()
    parser.feed(page)
    parser.close()


def assemble(private=None):
    frame = read_part("frame.html")
    for token, name, tag in PARTS:
        check(frame.count(token) == 1, f"Expected exactly one {token} in frame.html")
        content = private if name == "data.js" and private is not None else read_part(name)
        check(not re.search(r"</" + tag + r"\b", content, re.I), f"Closing {tag} tag in {name}")
        check(not any(marker in content for marker, _, _ in PARTS), f"Nested placeholder in {name}")
        frame = frame.replace(token, content)
    audit(frame)
    return frame.rstrip().encode("utf-8") + b"\n" + TRAILER


def archive(page):
    # Store without compression for reproducibility across Python/zlib versions.
    buf = BytesIO()
    member = ZipInfo("index.html", date_time=(1980, 1, 1, 0, 0, 0))
    member.create_system = 3
    member.external_attr = 0o100644 << 16
    with ZipFile(buf, "w", compression=ZIP_STORED) as z:
        z.comment = STAMP
        z.writestr(member, page)
    return buf.getvalue()


def destination(path, is_zip):
    target = path.expanduser().absolute()
    check(target.suffix.lower() in ((".zip",) if is_zip else (".html", ".htm")),
          f"Unexpected output extension for {target.name}")
    for item in (*target.parents, target):
        check(not item.is_symlink(), f"Refusing symbolic link {item}")
    check(target.parent.is_dir(), f"Output directory does not exist: {target.parent}")
    target = target.resolve()
    check(target != SRC / "frame.html", "Refusing to overwrite frame.html")
    if target.exists():
        info = target.stat()
        check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
              f"Expected a regular unlinked destination: {target}")
        if is_zip:
            with ZipFile(target) as z:
                ours = (z.comment == STAMP and z.namelist() == ["index.html"]
                        and z.read("index.html").endswith(TRAILER))
        else:
            ours = target.read_bytes().endswith(TRAILER)
        check(ours, f"Existing file is not an APTO build: {target}")
    return target


def write(path, content):
    if path.exists() and path.read_bytes() == content:
        print(f"Unchanged {path}")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        pending = Path(temp.name)
        try:
            temp.write(content)
            temp.close()
            pending.chmod(0o644)
            os.replace(pending, path)
        finally:
            pending.unlink(missing_ok=True)
    print(f"Wrote {path} ({len(content):,} bytes)")


def main():
    from zipfile import BadZipFile
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT, help="HTML path, default project-root index.html")
    parser.add_argument("--zip", type=Path, help="Also create a deterministic archive containing index.html")
    args = parser.parse_args()
    try:
        page = assemble()
        outputs = [(destination(args.output, False), page)]
        if args.zip:
            outputs.append((destination(args.zip, True), archive(page)))
        # Complete validation of both destinations before replacing either.
        for path, data in outputs:
            write(path, data)
    except (OSError, ValueError, BadZipFile) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
