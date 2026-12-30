"""Verify a staged webpage and import it with no network access."""
import base64
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path

if __package__:
    from . import local_index
else:
    import local_index

MAX_INPUT = 8192


def verified_staging(directory, metadata):
    name = metadata["filename"]
    title = metadata["title"]
    url = metadata["source_url"]
    size = metadata["bytes"]
    if not isinstance(name, str) or not re.fullmatch(r"[0-9a-f]{64}\.txt", name):
        raise ValueError("Invalid staged filename.")
    if not isinstance(title, str) or not isinstance(url, str):
        raise ValueError("Invalid source metadata.")
    if not url.startswith("https://") or local_index.validate_metadata(title, url) != (title, url):
        raise ValueError("Invalid source metadata.")
    if type(size) is not int or not 1 <= size <= local_index.MAX_BYTES:
        raise ValueError("Invalid staged file size.")
    path = directory / name
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected regular staged file.")
    with path.open("rb") as handle:
        data = handle.read(local_index.MAX_BYTES + 1)
    if len(data) != size or not data.endswith(b"\n"):
        raise ValueError("Staged file size or format changed.")
    text = data.decode("utf-8")
    # Match fetch_page.save's content address and metadata exactly.
    digest = hashlib.sha256(json.dumps([url, title, text[:-1]], ensure_ascii=True)
                            .encode("ascii")).hexdigest()
    if name != digest + ".txt":
        raise ValueError("Staged file integrity mismatch.")
    return text, title, url


def import_staged(db, directory, metadata):
    text, title, url = verified_staging(directory, metadata)
    # Same bytes as the prior manual copy/import, with no reread after verification.
    result = local_index.import_text(db, text, title, url)
    return {**result, "title": title, "source_url": url,
            "provenance": "staging integrity checked; content claims not verified"}


def main():
    try:
        raw = sys.stdin.buffer.readline(MAX_INPUT + 1).strip()
        if len(raw) > MAX_INPUT:
            raise ValueError("Input too large.")
        metadata = json.loads(base64.b64decode(raw, validate=True).decode("utf-8"))
        if not isinstance(metadata, dict):
            raise ValueError("Invalid metadata.")
        with local_index.connect(local_index.DATABASE) as db:
            result = import_staged(db, Path("/staging"), metadata)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error):
        print("Staged import failed; no network fallback.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
