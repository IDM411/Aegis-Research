"""Bounded local search API client. Never fetch result URLs or invoke a model."""
import base64
import json
import sys
import urllib.parse
import urllib.request

ENDPOINT = "http://127.0.0.1:8080/search"
ENGINE_GROUPS = {"both": "duckduckgo,brave", "duckduckgo": "duckduckgo", "brave": "brave"}
MAX_BYTES = 1024 * 1024
MAX_RESULTS = 8


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def make_request(query, engine='both'):
    if engine not in ENGINE_GROUPS:
        raise ValueError('Unknown search engine selection.')
    query = query.strip()
    if not query or len(query) > 300 or any(ord(ch) < 32 for ch in query):
        raise ValueError("Query must be 1–300 printable characters.")
    body = urllib.parse.urlencode({
        "q": query, "format": "json", "engines": ENGINE_GROUPS[engine],
        "safesearch": 2, "language": "en", "pageno": 1,
    }).encode("utf-8")
    return urllib.request.Request(ENDPOINT, data=body, method="POST",
                                  headers={"Content-Type": "application/x-www-form-urlencoded"})


def engine_errors(data):
    """Return only allowlisted engine names and coarse error categories."""
    errors = data.get("unresponsive_engines")
    if not isinstance(errors, list):
        return []
    out = []
    for item in errors[:10]:
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            continue
        name = item[0] if item[0] in ("duckduckgo", "brave") else "unknown"
        reason = str(item[1]).lower()
        category = "other"
        for label, terms in (
            ("captcha", ("captcha",)),
            ("rate_limit", ("429", "too many requests", "rate limit")),
            ("timeout", ("timeout", "timed out")),
            ("dns_or_connection", ("dns", "connection", "network", "resolve")),
            ("forbidden", ("403", "forbidden", "access denied")),
            ("suspended", ("suspended",)),
            ("engine_unavailable", ("engine not found", "unavailable", "disabled")),
            ("http_error", ("http", "status code")),
        ):
            if any(term in reason for term in terms):
                category = label
                break
        out.append({"engine": name, "category": category})
    return out


def clean_results(data):
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise ValueError("Invalid search response.")
    citations = []
    for item in data["results"]:
        if not isinstance(item, dict):
            continue
        url = item.get("url")
        if not isinstance(url, str) or len(url) > 2048 or any(ord(ch) < 32 for ch in url):
            continue
        try:
            parsed = urllib.parse.urlsplit(url)
            if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
                continue
        except ValueError:
            continue
        citations.append({
            "title": str(item.get("title") or "")[:300],
            "url": url,
            "snippet": str(item.get("content") or "")[:500],
            "engine": str(item.get("engine") or "")[:80],
        })
        if len(citations) >= MAX_RESULTS:
            break
    return {
        "results": citations,
        "upstream_reported_errors": bool(data.get("unresponsive_engines")),
        "engine_errors": engine_errors(data),
    }


def search(query, engine='both'):
    request = make_request(query, engine)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=25) as response:
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Search response exceeded size limit.")
    return clean_results(json.loads(raw))


def main():
    try:
        encoded = sys.stdin.readline(2049).strip()
        query = base64.b64decode(encoded, validate=True).decode("utf-8")
        engine = sys.argv[1] if len(sys.argv) > 1 else 'both'
        output = search(query, engine)
        print(json.dumps(output, indent=2, ensure_ascii=True))
        if not output["results"]:
            print("No usable results; do not invent sources or fall back.", file=sys.stderr)
            return 1
        return 0
    except Exception as exc:
        # Avoid leaking query text or server response bodies into terminal logs.
        print(f"Search failed ({type(exc).__name__}); no alternate provider was attempted by this client.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
