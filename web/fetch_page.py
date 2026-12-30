"""One explicitly approved HTTPS GET, with no redirects, proxies or model access."""
import base64
import hashlib
import http.client
import ipaddress
import json
import re
import signal
import socket
import ssl
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

MAX_BYTES = 1024 * 1024
TIMEOUT = 20
STAGING = Path("/staging")
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
BLOCKED_SUFFIXES = ("local", "localhost", "internal", "lan", "home", "test", "invalid", "onion")


def validate_url(url):
    if (not url or len(url) > 2048 or not url.isascii()
            or any(ord(c) <= 32 or ord(c) == 127 for c in url)
            or any(c in url for c in ("\\", "?", "#"))):
        raise ValueError("Use an ASCII HTTPS URL without query, fragment or whitespace.")
    parts = urlsplit(url)
    host = parts.hostname or ""
    labels = host.split(".")
    if (parts.scheme != "https" or parts.netloc != host
            or len(host) > 253 or len(labels) < 2
            or any(not LABEL.fullmatch(label) for label in labels)
            or not re.fullmatch(r"[a-z]{2,63}", labels[-1])
            or labels[-1] in BLOCKED_SUFFIXES):
        raise ValueError("Use a lowercase public DNS hostname; no ports, credentials or IP literals.")
    return host, parts.path or "/"


def public_ipv4(value):
    ip = ipaddress.IPv4Address(value)
    if (not ip.is_global or ip.is_multicast or ip.is_reserved
            or ip.is_loopback or ip.is_link_local or ip.is_unspecified):
        raise ValueError("Non-public IPv4 answer rejected.")
    return str(ip)


def resolve_public(host):
    # Trailing dot prevents DNS search suffix expansion. IPv4-only by design.
    answers = socket.getaddrinfo(host + ".", 443, socket.AF_INET, socket.SOCK_STREAM,
                                 socket.IPPROTO_TCP)
    if not answers:
        raise ValueError("No IPv4 address.")
    # Reject the entire set if any returned address is non-public.
    return list(dict.fromkeys(public_ipv4(row[4][0]) for row in answers))


class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, address):
        super().__init__(host, port=443, timeout=TIMEOUT,
                         context=ssl.create_default_context())
        self.address = public_ipv4(address)

    def connect(self):
        # Numeric socket connection; no second DNS lookup, proxy or redirect.
        raw = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            raw.settimeout(TIMEOUT)
            raw.connect((self.address, 443))
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except BaseException:
            raw.close()
            raise


def retrieve(url):
    host, path = validate_url(url)
    address = resolve_public(host)[0]
    conn = PinnedHTTPS(host, address)
    try:
        conn.request("GET", path, headers={
            "User-Agent": "AegisResearch/0.1 (manual public webpage retrieval)",
            "Accept": "text/html, text/plain",
            "Accept-Encoding": "identity",
            "Connection": "close",
        })
        with conn.getresponse() as response:
            if response.status != 200:
                raise ValueError("Only HTTP 200 accepted; redirects and blocks are not followed.")
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                raise ValueError("Compressed responses not accepted.")
            if len(response.headers.get_all("Content-Type", [])) != 1:
                raise ValueError("Missing or ambiguous content type.")
            kind = response.headers.get_content_type()
            if kind not in ("text/html", "text/plain"):
                raise ValueError("Only HTML and plain text are accepted.")
            lengths = response.headers.get_all("Content-Length", [])
            if len(lengths) > 1 or (lengths and (
                    not lengths[0].isdigit() or int(lengths[0]) > MAX_BYTES)):
                raise ValueError("Invalid or oversized response length.")
            charset = response.headers.get_content_charset() or "utf-8"
            if charset.lower() not in ("utf-8", "utf8", "us-ascii", "ascii"):
                raise ValueError("Only UTF-8 and ASCII responses are supported.")
            body = response.read(MAX_BYTES + 1)
            if lengths and len(body) != int(lengths[0]):
                raise ValueError("Incomplete response.")
            if len(body) > MAX_BYTES:
                raise ValueError("Response exceeds 1 MiB.")
            text = body.decode("utf-8-sig" if charset.lower() in ("utf-8", "utf8")
                               else "ascii", errors="strict")
            return extract(kind, text, host)
    finally:
        conn.close()


class Extractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg", "iframe",
            "object", "canvas", "nav", "footer", "aside"}
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6",
             "pre", "article", "section", "tr", "blockquote"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = []
        self.in_head = False
        self.in_title = False
        self.title = []
        self.body = []

    def handle_starttag(self, tag, attrs):
        if self.skip or tag in self.SKIP:
            # Only track skipped elements, not void tags nested inside them.
            if tag in self.SKIP:
                self.skip.append(tag)
            return
        if tag == "head":
            self.in_head = True
        elif tag == "title":
            self.in_title = True
        elif tag in self.BLOCK and not self.in_head:
            self.body.append("\n")

    def handle_startendtag(self, tag, attrs):
        if tag in self.BLOCK and not self.skip and not self.in_head:
            self.body.append("\n")

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
            return
        if tag == "head":
            self.in_head = False
            self.in_title = False
        elif tag == "title":
            self.in_title = False
        elif tag in self.BLOCK and not self.in_head:
            self.body.append("\n")

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_title:
            self.title.append(data)
        elif not self.in_head:
            self.body.append(data)


def clean(value):
    # Drop terminal/control characters except newlines/tabs before whitespace normalization.
    return "".join(c for c in value if c in "\n\t" or c.isprintable())


def extract(kind, text, host):
    if kind == "text/html":
        parser = Extractor()
        parser.feed(text)
        parser.close()
        title = re.sub(r"\s+", " ", clean("".join(parser.title))).strip()[:200] or host
        text = "".join(parser.body)
    else:
        title = host
    text = "\n".join(line for line in
                     (re.sub(r"[^\S\n]+", " ", line).strip()
                      for line in clean(text).splitlines()) if line).strip()
    if not text or len(text.encode("utf-8")) > MAX_BYTES:
        raise ValueError("No usable bounded text.")
    return title, text


def save(staging, url, title, text):
    # New content-addressed file; never overwrite previously collected material.
    data = (text + "\n").encode("utf-8")
    if len(data) > MAX_BYTES:
        raise ValueError("Extracted text exceeds 1 MiB.")
    digest = hashlib.sha256(json.dumps([url, title, text], ensure_ascii=True)
                            .encode("ascii")).hexdigest()
    name = digest + ".txt"
    try:
        with (staging / name).open("xb") as handle:
            handle.write(data)
    except FileExistsError:
        # An existing filename may have been modified by the owner. Verify contents.
        path = staging / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Unsafe existing staging path.")
        with path.open("rb") as handle:
            if handle.read(MAX_BYTES + 1) != data:
                raise ValueError("Existing staged file differs; not overwritten.")
    return {"filename": name, "title": title, "source_url": url,
            "bytes": len(data), "scope": "staged text; not indexed",
            "provenance": "direct HTTPS response; content claims not verified"}


def approved_url():
    url = input("Enter a public, nonsensitive HTTPS webpage URL: ")
    validate_url(url)
    print("Exact URL:", url)
    print("The website and DNS infrastructure may see your IP/domain/request. No VPN enforcement.")
    return url if input("Type FETCH to approve this one request: ") == "FETCH" else None


def timeout_handler(signum, frame):
    raise TimeoutError("Retrieval deadline exceeded.")


def approved_stdin():
    # Only the interactive host wrapper invokes this mode after exact FETCH consent.
    raw = sys.stdin.buffer.readline(4097).strip()
    if len(raw) > 4096:
        raise ValueError("Invalid input.")
    url = base64.b64decode(raw, validate=True).decode("utf-8")
    validate_url(url)
    return url


def main(argv=()):
    try:
        if list(argv) == ["--approved-stdin"]:
            url = approved_stdin()
        elif not argv:
            url = approved_url()
        else:
            raise ValueError("Unknown invocation.")
        if url is None:
            print("Cancelled; no DNS or HTTP request attempted.")
            return 0
        signal.signal(signal.SIGALRM, timeout_handler)
        signal.setitimer(signal.ITIMER_REAL, TIMEOUT)
        try:
            title, text = retrieve(url)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        print(json.dumps(save(STAGING, url, title, text), indent=2, ensure_ascii=True))
        return 0
    except (ValueError, OSError, http.client.HTTPException, EOFError, KeyboardInterrupt) as exc:
        print(f"Fetch failed ({type(exc).__name__}); no alternate URL/provider attempted.",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
