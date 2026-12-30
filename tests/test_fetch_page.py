import email.message
import pathlib
import tempfile
import unittest
from unittest.mock import Mock, patch
from web import fetch_page as fetch


class FetchTests(unittest.TestCase):
    def test_url_boundary(self):
        self.assertEqual(fetch.validate_url("https://docs.python.org/3/tutorial/"),
                         ("docs.python.org", "/3/tutorial/"))
        for url in (
            "http://example.org", "https://127.0.0.1", "https://[::1]",
            "https://host.docker.internal", "https://example.org:443/",
            "https://user@example.org/", "https://localhost", "https://foo.local",
            "https://example.org/?secret=1", "https://example.org/#anchor",
            "https://example.org/\n", "https://example.org/\\path",
            "https://2130706433/", "https://example.org/é",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                fetch.validate_url(url)

    def test_dns_rejects_all_if_mixed(self):
        for ip in ("127.0.0.1", "10.1.2.3", "192.168.1.1", "169.254.169.254",
                   "100.64.0.1", "0.0.0.0", "224.1.2.3", "240.0.0.1"):
            with self.subTest(ip=ip), self.assertRaises(ValueError):
                fetch.public_ipv4(ip)
        with patch.object(fetch.socket, "getaddrinfo", return_value=[
            (None, None, None, None, ("8.8.8.8", 443)),
            (None, None, None, None, ("127.0.0.1", 443)),
        ]) as dns:
            with self.assertRaises(ValueError):
                fetch.resolve_public("example.org")
            self.assertEqual(dns.call_args.args[0], "example.org.")
        with patch.object(fetch.socket, "getaddrinfo", return_value=[
            (None, None, None, None, ("8.8.8.8", 443)),
            (None, None, None, None, ("8.8.8.8", 443)),
        ]):
            self.assertEqual(fetch.resolve_public("example.org"), ["8.8.8.8"])

    def test_pinned_socket_and_tls_hostname(self):
        ssl_context = Mock()
        with patch.object(fetch.ssl, "create_default_context", return_value=ssl_context), \
                patch.object(fetch.socket, "socket") as sock, \
                patch.object(fetch.socket, "getaddrinfo", side_effect=AssertionError("DNS relookup")):
            conn = fetch.PinnedHTTPS("example.org", "8.8.8.8")
            conn.connect()
        sock.return_value.connect.assert_called_once_with(("8.8.8.8", 443))
        ssl_context.wrap_socket.assert_called_once_with(sock.return_value,
                                                       server_hostname="example.org")

    def test_approval_cancellation_no_network(self):
        with patch("builtins.input", side_effect=["https://example.org/", "NO"]), \
                patch.object(fetch, "retrieve", side_effect=AssertionError("network")):
            self.assertEqual(fetch.main(), 0)

    def mock_response(self, status=200, mime="text/html; charset=utf-8", body=b"<p>Example</p>",
                      extra=None):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.status = status
        response.headers = email.message.Message()
        response.headers["Content-Type"] = mime
        for key, value in (extra or {}).items():
            response.headers[key] = value
        response.getheader.side_effect = response.headers.get
        response.read.return_value = body
        conn = Mock()
        conn.getresponse.return_value = response
        return conn, response

    def test_one_get_and_no_subresource_fetch(self):
        conn, response = self.mock_response(body=b"<title>Test</title><p>evidence</p><img src='https://other.org/x'>")
        with patch.object(fetch, "resolve_public", return_value=["8.8.8.8"]) as dns, \
                patch.object(fetch, "PinnedHTTPS", return_value=conn) as https:
            self.assertEqual(fetch.retrieve("https://example.org/page"), ("Test", "evidence"))
            dns.assert_called_once_with("example.org")
            https.assert_called_once_with("example.org", "8.8.8.8")
        conn.request.assert_called_once()
        self.assertEqual(conn.request.call_args.args, ("GET", "/page"))
        self.assertNotIn("Cookie", conn.request.call_args.kwargs["headers"])
        response.read.assert_called_once_with(fetch.MAX_BYTES + 1)
        conn.close.assert_called_once()

    def test_reject_redirect_and_unusable_responses(self):
        for kw in (
            {"status": 302}, {"status": 429}, {"status": 403},
            {"mime": "application/pdf"}, {"mime": "text/html; charset=latin1"},
            {"extra": {"Content-Encoding": "gzip"}},
            {"extra": {"Content-Length": str(fetch.MAX_BYTES + 1)}},
            {"extra": {"Content-Length": "999"}},
            {"body": b"x" * (fetch.MAX_BYTES + 1)},
            {"body": b"<script>hidden()</script>"},
        ):
            with self.subTest(kw=list(kw)):
                conn, _ = self.mock_response(**kw)
                with patch.object(fetch, "resolve_public", return_value=["8.8.8.8"]), \
                        patch.object(fetch, "PinnedHTTPS", return_value=conn):
                    with self.assertRaises(ValueError):
                        fetch.retrieve("https://example.org/page")
                conn.request.assert_called_once()
                conn.close.assert_called_once()

    def test_extracts_only_text(self):
        title, text = fetch.extract("text/html", """<html><head><title>Page &amp; title</title>
          <script>secret</script></head><body><nav>ignore</nav><h1>Heading</h1>
          <p>Python <b>list</b> comprehension</p><script>bad()</script>
          <style>bad</style><iframe>bad</iframe><footer>ignore</footer></body></html>""",
          "example.org")
        self.assertEqual(title, "Page & title")
        self.assertEqual(text, "Heading\nPython list comprehension")

    def test_stage_write_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = pathlib.Path(tmp)
            result = fetch.save(directory, "https://example.org", "Example", "text")
            path = directory / result["filename"]
            self.assertEqual(path.read_text(), "text\n")
            self.assertEqual(fetch.save(directory, "https://example.org", "Example", "text"), result)
            path.write_text("changed")
            with self.assertRaises(ValueError):
                fetch.save(directory, "https://example.org", "Example", "text")
            self.assertEqual(path.read_text(), "changed")

    def test_worker_mount_separation(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        script = (root / "scripts/Fetch-Aegis.ps1").read_text()
        for required in ("--pull never", "--network bridge", "--read-only",
                         "--cap-drop ALL", "target=/web,readonly", "target=/staging"):
            self.assertIn(required, script)
        for forbidden in ("--privileged", "--publish", "webui-data", "target=/index",
                          "target=/sources", "host.docker.internal"):
            self.assertNotIn(forbidden, script)


if __name__ == "__main__":
    unittest.main()
