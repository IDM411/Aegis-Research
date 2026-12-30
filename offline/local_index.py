"""Offline, explicit text imports and bounded local passage retrieval."""
import argparse
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urlsplit

MAX_BYTES = 1024 * 1024
PASSAGE_CHARS = 1200
OVERLAP = 150
MAX_RESULTS = 5
SOURCES = Path("/sources")
DATABASE = Path("/index/aegis.sqlite3")


def read_source(directory, name):
    if (not name or name in (".", "..") or "/" in name or "\\" in name
            or Path(name).suffix.lower() not in (".txt", ".md")):
        raise ValueError("Choose a single .txt or .md filename in the sources folder.")
    path = directory / name
    if path.is_symlink() or not path.is_file():
        raise ValueError("Source must be a regular file, not a symlink.")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Source exceeds 1 MiB.")
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    if not text.strip() or "\x00" in text:
        raise ValueError("Source must contain nonempty UTF-8 text.")
    return text


def validate_metadata(title, url):
    title, url = title.strip(), url.strip()
    if not title or len(title) > 200 or any(ord(c) < 32 for c in title):
        raise ValueError("Title must be 1–200 printable characters.")
    if url:
        parsed = urlsplit(url)
        if (len(url) > 2048 or any(ord(c) <= 32 for c in url)
                or parsed.scheme not in ("http", "https") or not parsed.hostname
                or parsed.username is not None or parsed.password is not None
                or parsed.query):
            raise ValueError("Optional provenance URL must be HTTP(S), without credentials or query.")
    return title, url


def connect(path):
    db = sqlite3.connect(path)
    try:
        db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS passages USING fts5("
                   "source_id UNINDEXED, part UNINDEXED, title, url UNINDEXED, body)")
    except Exception:
        db.close()
        raise
    return db


def import_source(db, directory, name, title, url=""):
    text = read_source(directory, name)
    return import_text(db, text, title, url)


def import_text(db, text, title, url=""):
    title, url = validate_metadata(title, url)
    if not text.strip() or "\x00" in text or len(text.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Source must contain bounded nonempty UTF-8 text.")
    source_id = hashlib.sha256(json.dumps([title, url, text], ensure_ascii=True)
                               .encode("ascii")).hexdigest()
    with db:
        # SQLite serializes writes; acquire write lock before checking for duplicates.
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM passages WHERE source_id=? LIMIT 1",
                      (source_id,)).fetchone():
            return {"source_id": source_id, "imported": False}
        part = 0
        start = 0
        while start < len(text):
            part += 1
            end = min(start + PASSAGE_CHARS, len(text))
            db.execute("INSERT INTO passages VALUES (?, ?, ?, ?, ?)",
                       (source_id, part, title, url, text[start:end]))
            if end == len(text):
                break
            start = end - OVERLAP
    return {"source_id": source_id, "imported": True, "passages": part}


def search(db, query):
    if len(query) > 300 or any(ord(c) < 32 for c in query):
        raise ValueError("Query must be at most 300 printable characters.")
    words = re.findall(r"[^\W_]+", query, flags=re.UNICODE)
    if not 1 <= len(words) <= 20:
        raise ValueError("Enter 1–20 search terms.")
    # Literal terms only: no user-controlled FTS operators or SQL.
    expression = " AND ".join('"' + word + '"' for word in words)
    rows = db.execute(
        "SELECT source_id, part, title, url, body FROM passages "
        "WHERE passages MATCH ? ORDER BY bm25(passages), source_id, part LIMIT ?",
        (expression, MAX_RESULTS))
    return {"results": [
        {"citation": f"{sid}:{part}", "title": title,
         "source_url": url or None, "passage": body}
        for sid, part, title, url, body in rows],
        "scope": "local imports only", "provenance": "user-supplied; not independently verified"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("import", "search"))
    args = parser.parse_args()
    try:
        with connect(DATABASE) as db:
            if args.action == "import":
                name = input("Filename in data/offline/sources: ")
                title = input("Source title: ")
                url = input("Optional public source URL (metadata only): ")
                result = import_source(db, SOURCES, name, title, url)
            else:
                result = search(db, input("Local search query: "))
        print(json.dumps(result, indent=2, ensure_ascii=True))
        if args.action == "search" and not result["results"]:
            print("No local matches. No external search was attempted.", file=sys.stderr)
            return 1
        return 0
    except (ValueError, OSError, sqlite3.Error, EOFError, KeyboardInterrupt) as exc:
        print(f"Offline operation failed ({type(exc).__name__}). No network fallback.",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
