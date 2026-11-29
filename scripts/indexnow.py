#!/usr/bin/env python3
"""Tell IndexNow (Bing and its partners) which live URLs changed; run after a production deploy."""

import argparse
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
ENDPOINT = "https://api.indexnow.org/indexnow"
DEFAULT_SITEMAP = "https://lanespire.com/sitemap.xml"
USER_AGENT = "lanespire-indexnow/1.0"


def find_key() -> str:
    for path in sorted((ROOT / "static").glob("*.txt")):
        if re.fullmatch(r"[0-9a-f]{32}", path.stem) and path.read_text().strip() == path.stem:
            return path.stem
    sys.exit("IndexNow key file not found in static/")


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read().decode("utf-8")


def sitemap_urls(sitemap: str) -> list[str]:
    return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", fetch(sitemap))


def submit(host: str, key: str, urls: list[str]) -> int:
    body = {
        "host": host,
        "key": key,
        "keyLocation": f"https://{host}/{key}.txt",
        "urlList": urls,
    }
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": USER_AGENT},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urls", nargs="*", help="URLs to submit (default: every URL in the live sitemap)")
    parser.add_argument("--sitemap", default=DEFAULT_SITEMAP)
    parser.add_argument("--dry-run", action="store_true", help="check the key files and print the plan only")
    args = parser.parse_args()

    key = find_key()
    by_host: dict[str, list[str]] = {}
    for url in args.urls or sitemap_urls(args.sitemap):
        by_host.setdefault(urlsplit(url).netloc, []).append(url)

    failed = False
    for host, urls in by_host.items():
        try:
            key_is_live = fetch(f"https://{host}/{key}.txt").strip() == key
        except (urllib.error.URLError, TimeoutError):
            key_is_live = False
        if not key_is_live:
            print(f"{host}: key file is not live, skipped")
            failed = True
            continue
        if args.dry_run:
            print(f"{host}: would submit {len(urls)} URL(s)")
            continue
        status = submit(host, key, urls)
        print(f"{host}: HTTP {status} for {len(urls)} URL(s)")
        failed = failed or status not in (200, 202)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
