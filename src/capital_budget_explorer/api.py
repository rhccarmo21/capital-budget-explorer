"""Local read-only HTTP service for fiscal intelligence."""

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import ProxyHandler, Request, build_opener


def metadata(payload):
    return {key: value for key, value in payload.items() if key != "views"}


def parse_selection(query, payload):
    params = parse_qs(
        query,
        keep_blank_values=True,
        strict_parsing=True,
        max_num_fields=2,
    )

    if not set(params) <= {"region", "function"}:
        raise ValueError("Unknown query parameter")

    if any(len(values) != 1 for values in params.values()):
        raise ValueError("Repeated query parameter")

    region = params.get("region", ["all"])[0]
    function = params.get("function", ["total"])[0]

    key = f"{region}|{function}"

    if key not in payload["views"]:
        raise ValueError("Unknown region or function")

    return key


def json_bytes(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    ).encode("utf-8")


def make_server(directory, port, quiet=False):
    directory = Path(directory)

    payload = json.loads(
        (directory / "dashboard-data.json").read_text(encoding="utf-8")
    )

    html = (directory / "index.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, message, *args):
            if not quiet:
                super().log_message(message, *args)

        def respond(self, status, body, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def respond_json(self, status, value):
            self.respond(
                status,
                json_bytes(value),
                "application/json; charset=utf-8",
            )

        def do_GET(self):
            host = self.headers.get("Host", "")
            hostname = host.partition(":")[0].lower()

            if hostname not in {"127.0.0.1", "localhost"}:
                self.respond_json(403, {"error": "Host not allowed"})
                return

            target = urlsplit(self.path)

            if target.path == "/" and not target.query:
                self.respond(200, html, "text/html; charset=utf-8")

            elif target.path == "/health" and not target.query:
                self.respond_json(
                    200,
                    {
                        "status": "ok",
                        "service": "capital-budget-explorer",
                        "year": payload["year"],
                        "available_views": len(payload["views"]),
                    },
                )

            elif target.path == "/api/v1/metadata" and not target.query:
                self.respond_json(200, metadata(payload))

            elif target.path == "/api/v1/indicators":
                try:
                    key = parse_selection(target.query, payload)
                except ValueError as exc:
                    self.respond_json(400, {"error": str(exc)})
                    return

                self.respond_json(200, payload["views"][key])

            else:
                self.respond_json(404, {"error": "Endpoint not found"})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def check_service(directory):
    """Exercise real HTTP requests against a temporary local server."""

    directory = Path(directory)

    expected = json.loads(
        (directory / "dashboard-data.json").read_text(encoding="utf-8")
    )

    server = make_server(directory, 0, quiet=True)

    thread = threading.Thread(
        target=server.serve_forever,
        daemon=True,
    )

    thread.start()

    address = f"http://127.0.0.1:{server.server_port}"
    opener = build_opener(ProxyHandler({}))

    def get_json(path):
        with opener.open(address + path, timeout=5) as response:
            assert response.status == 200
            assert response.headers.get_content_type() == ("application/json")
            return json.load(response)

    def expect_error(path, status, headers=None):
        request = Request(
            address + path,
            headers=headers or {},
        )

        try:
            with opener.open(request, timeout=5):
                raise AssertionError("Expected HTTP error")

        except HTTPError as exc:
            assert exc.code == status
            exc.close()

    try:
        health = get_json("/health")
        assert health["status"] == "ok"

        assert get_json("/api/v1/metadata") == metadata(expected)

        with opener.open(address + "/", timeout=5) as response:
            assert response.read() == (directory / "index.html").read_bytes()

        for key, view in expected["views"].items():
            region, function = key.split("|")

            query = urlencode(
                {
                    "region": region,
                    "function": function,
                }
            )

            result = get_json("/api/v1/indicators?" + query)

            assert result == view, key

        assert get_json("/api/v1/indicators") == (expected["views"]["all|total"])

        errors = [
            ("/api/v1/indicators?region=invalid", 400),
            ("/api/v1/indicators?function=invalid", 400),
            ("/api/v1/indicators?region=all&region=all", 400),
            ("/api/v1/indicators?unknown=1", 400),
            ("/api/v1/indicators?region=", 400),
            ("/api/v1/unknown", 404),
            ("/dashboard-data.json", 404),
        ]

        for path, status in errors:
            expect_error(path, status)

        expect_error(
            "/health",
            403,
            headers={"Host": "example.invalid"},
        )

        sanitation = get_json("/api/v1/indicators?function=17")

        assert sanitation["summary"]["observed"] == 24

        assert {
            row["capital"]
            for row in sanitation["rows"]
            if row["status"] == "not_reported"
        } == {"Natal", "Campo Grande"}

        result = {
            "http_service": "PASSED",
            "bind_address": "127.0.0.1",
            "views_verified": len(expected["views"]),
            "negative_http_tests_passed": len(errors) + 1,
            "metadata_equivalence": True,
            "html_response_verified": True,
            "missing_observations_preserved": True,
            "browser_interaction_tested": False,
        }

        print(json.dumps(result, indent=2))
        return result

    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--directory",
        type=Path,
        default=Path(__file__).resolve().parent,
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8765,
    )

    parser.add_argument(
        "--check",
        action="store_true",
    )

    args = parser.parse_args()

    if args.check:
        check_service(args.directory)
        return

    with make_server(args.directory, args.port) as server:
        print(
            f"Capital Budget Explorer: http://127.0.0.1:{server.server_port}",
            flush=True,
        )

        try:
            server.serve_forever()

        except KeyboardInterrupt:
            print("\nServer stopped")


if __name__ == "__main__":
    main()
