# SPDX-License-Identifier: MPL-2.0
"""Make one CaltechDATA REST API request and write the response to stdout."""

import argparse
import http.client
import os
import re
import shutil
import socket
import sys
from contextlib import ExitStack
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=("GET", "POST", "PUT", "DELETE"))
    parser.add_argument("path", help="URL-encoded path rooted at /api/")
    parser.add_argument("--auth", action="store_true", help="Use the selected instance's token")
    parser.add_argument("--test", action="store_true", help="Use data.caltechlibrary.dev")
    payload = parser.add_mutually_exclusive_group()
    payload.add_argument("--json", type=Path, help="JSON request body file")
    payload.add_argument("--upload", type=Path, help="File to stream by PUT")
    args = parser.parse_args()

    if not args.path.startswith("/api/") or not re.fullmatch(r"[!-~]+", args.path):
        parser.error("use a URL-encoded /api/ path")
    url = urlsplit(args.path)
    if "#" in args.path or any(
        key.lower() == "access_token" for key, _ in parse_qsl(url.query)
    ):
        parser.error("omit fragments and access_token query parameters")
    if args.method != "GET" and not args.auth:
        parser.error("write requests require --auth")
    if args.upload and args.method != "PUT":
        parser.error("--upload requires PUT")
    if args.json and args.method not in ("POST", "PUT"):
        parser.error("--json requires POST or PUT")

    host, token_name = (
        ("data.caltechlibrary.dev", "CaltechData_Test_Token")
        if args.test
        else ("data.caltech.edu", "CaltechData_Token")
    )
    token = ""
    headers = {"User-Agent": "CaltechDATA-Skill/1.0"}
    if not url.path.endswith("/content"):
        headers["Accept"] = "application/json"
    if args.auth:
        token = os.environ.get(token_name, "")
        if not token:
            parser.error(f"--auth requires an exported {token_name} environment variable")
        if not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", token):
            parser.error(f"{token_name} must contain a single valid bearer token")
        headers["Authorization"] = f"Bearer {token}"

    try:
        with ExitStack() as stack:
            body = None
            body_path = args.json or args.upload
            if body_path:
                body = stack.enter_context(body_path.open("rb"))
                headers["Content-Length"] = str(os.fstat(body.fileno()).st_size)
                headers["Content-Type"] = "application/json" if args.json else "application/octet-stream"
            conn = http.client.HTTPSConnection(host, timeout=60)
            stack.callback(conn.close)
            conn.request(args.method, args.path, body=body, headers=headers)
            response = conn.getresponse()
            stack.callback(response.close)
            if not 200 <= response.status < 300:
                print(f"CaltechDATA HTTP {response.status}", file=sys.stderr)
                retry = response.getheader("Retry-After")
                if retry:
                    print("Retry-After:", retry.replace(token, "[redacted]") if token else retry, file=sys.stderr)
                if response.status in (400, 409, 422) and "json" in response.getheader("Content-Type", ""):
                    detail = response.read(8192).decode("utf-8", errors="replace")
                    print(detail.replace(token, "[redacted]") if token else detail, file=sys.stderr)
                return 1
            shutil.copyfileobj(response, sys.stdout.buffer)
            if response.length:
                print("Incomplete HTTP response body", file=sys.stderr)
                return 1
    except socket.gaierror:
        print(f"Could not resolve {host}", file=sys.stderr)
        return 1
    except (OSError, http.client.HTTPException) as exc:
        print(f"CaltechDATA request failed ({type(exc).__name__})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
