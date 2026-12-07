# SPDX-License-Identifier: MPL-2.0
"""Make one Zenodo API request. Credentials stay inside the process."""
import argparse
import http.client
import os
import re
import shutil
import sys
from contextlib import ExitStack
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=["GET", "POST", "PUT", "DELETE"])
    parser.add_argument("path", help="Encoded /api/... path, including optional query")
    parser.add_argument("--auth", action="store_true", help="Use the production token")
    parser.add_argument("--sandbox", action="store_true")
    parser.add_argument("--sandbox-token-file", type=Path)
    payload = parser.add_mutually_exclusive_group()
    payload.add_argument("--json", type=Path, help="JSON request body file")
    payload.add_argument("--upload", type=Path, help="Raw file to stream by PUT")
    args = parser.parse_args()
    url = urlsplit(args.path)
    if not args.path.startswith("/api/") or url.netloc or url.fragment:
        parser.error("use an encoded /api/ path")
    if any(k.lower() == "access_token" for k, _ in parse_qsl(url.query)):
        parser.error("use bearer authentication instead of access_token in the URL")
    if args.sandbox and args.auth or args.sandbox_token_file and not args.sandbox:
        parser.error("use --auth for production or --sandbox --sandbox-token-file PATH")
    if args.upload and args.method != "PUT":
        parser.error("uploads use PUT")
    token = ""
    if args.auth:
        token = os.environ.get("Zenodo_Token", "")
        if not token:
            parser.error("--auth requires an exported Zenodo_Token environment variable")
    elif args.sandbox_token_file:
        try:
            token = args.sandbox_token_file.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeError):
            parser.error("could not read the sandbox token file")

    headers = {"User-Agent": "Zenodo-Skill/1.0"}
    if args.auth or args.sandbox_token_file:
        if not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", token):
            parser.error("expected a single valid bearer token")
        headers["Authorization"] = "Bearer " + token
    host = "sandbox.zenodo.org" if args.sandbox else "zenodo.org"
    with ExitStack() as stack:
        body = None
        path = args.json or args.upload
        if path:
            body = stack.enter_context(path.open("rb"))
            headers["Content-Type"] = "application/json" if args.json else "application/octet-stream"
            headers["Content-Length"] = str(path.stat().st_size)
        conn = http.client.HTTPSConnection(host, timeout=120)
        stack.callback(conn.close)
        conn.request(args.method, args.path, body=body, headers=headers)
        response = conn.getresponse()
        if not 200 <= response.status < 300:
            print(f"Zenodo HTTP {response.status}", file=sys.stderr)
            for key in ("Retry-After", "X-RateLimit-Reset"):
                if response.getheader(key):
                    print(key, response.getheader(key), file=sys.stderr)
            if response.status == 400 and response.getheader("Content-Type", "").startswith("application/json"):
                detail = response.read(8192).decode(errors="replace")
                if token:
                    detail = detail.replace(token, "[redacted]")
                print(detail, file=sys.stderr)
            return 1
        shutil.copyfileobj(response, sys.stdout.buffer)
        if response.length:
            print("Incomplete HTTP response body", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
