#!/usr/bin/env python3
"""Collect M3U entries from configured playlist endpoints and web pages."""

from __future__ import annotations

import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

SOURCES_FILE = "sources.txt"
OUTPUT_FILE = "playlist.m3u"
MAX_BYTES = 5 * 1024 * 1024
TIMEOUT_SECONDS = 20
USER_AGENT = "Mozilla/5.0 (compatible; M3U-refresh/1.0)"


def fetch(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError(f"Response exceeds {MAX_BYTES} bytes")
        return data.decode("utf-8-sig", errors="replace")


def parse_playlist(text: str, base_url: str) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    pending_info = ""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.upper().startswith("#EXTINF:"):
            pending_info = line
        elif not line.startswith("#") and line.lower().startswith(("http://", "https://")):
            info = pending_info or f"#EXTINF:-1,{urlparse(line).netloc}"
            entries.append((info, urljoin(base_url, line)))
            pending_info = ""
    return entries


def title_for(url: str) -> str:
    return urlparse(url).netloc or url


def discover_page_links(text: str, page_url: str) -> list[str]:
    # Capture ordinary links and common escaped player configuration URLs.
    candidates = re.findall(r"https?://[^\s\"'<>\\]+?\.m3u8(?:\?[^\s\"'<>\\]*)?", text, flags=re.I)
    candidates += [urljoin(page_url, path) for path in re.findall(
        r"(?:src|file|url|source)\s*[=:]\s*[\"']([^\"']+\.m3u8(?:\?[^\"']*)?)[\"']",
        text,
        flags=re.I,
    )]
    return list(dict.fromkeys(candidates))


def load_sources() -> list[tuple[str, str | None, str | None]]:
    """Read optional category, channel name, and URL from sources.txt.

    Accept:
      Category | Channel name | URL
      Category | Channel name   (on the line before the URL)
      Channel name | URL
      Channel name              (on the line before the URL)
    """
    items: list[tuple[str, str | None, str | None]] = []
    pending_name: str | None = None
    pending_category: str | None = None
    with open(SOURCES_FILE, encoding="utf-8-sig") as source_file:
        for raw_line in source_file:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue

            parts = [part.strip() for part in line.split("|")]
            if len(parts) >= 3 and parts[-1].lower().startswith(("http://", "https://")):
                category, name = parts[0], parts[1]
                url = "|".join(parts[2:]).strip()
            elif len(parts) == 2 and parts[1].lower().startswith(("http://", "https://")):
                category, name, url = None, parts[0], parts[1]
            elif len(parts) == 2:
                pending_category, pending_name = parts[0], parts[1]
                continue
            elif line.lower().startswith(("http://", "https://")):
                category, name, url = pending_category, pending_name, line
            else:
                tokens = line.split()
                url_index = next(
                    (index for index, token in enumerate(tokens)
                     if token.lower().startswith(("http://", "https://"))),
                    None,
                )
                if url_index is not None and url_index > 0:
                    category, name, url = pending_category, " ".join(tokens[:url_index]), " ".join(tokens[url_index:])
                else:
                    pending_category, pending_name = None, line
                    continue

            items.append((url, name or pending_name, category or pending_category))
            pending_name = None
            pending_category = None
    return items


def make_extinf(name: str, category: str | None = None) -> str:
    clean_name = " ".join(name.split())
    clean_category = " ".join((category or "").split()).replace('"', "'")
    if clean_category:
        return f'#EXTINF:-1 group-title="{clean_category}",{clean_name}'
    return f"#EXTINF:-1,{clean_name}"


def collect(
    source: str,
    channel_name: str | None = None,
    category: str | None = None,
) -> list[tuple[str, str]]:
    parsed = urlparse(source)
    query = parsed.query.lower()
    # Direct channel endpoints (including HLS .m3u8 URLs) are playlist items.
    # Only .m3u files are fetched and merged as playlist documents.
    is_direct_stream = (
        parsed.path.lower().endswith(".m3u8")
        or "/live/" in parsed.path.lower()
        or "live.php" in parsed.path.lower()
        or "extension=ts" in query
        or "extension=m3u8" in query
    )
    if is_direct_stream:
        name = channel_name or title_for(source)
        return [(make_extinf(name, category), source)]

    body = fetch(source)
    if "#EXTM3U" in body[:2048].upper():
        return parse_playlist(body, source)

    if parsed.path.lower().endswith(".m3u"):
        return [(make_extinf(channel_name or title_for(source), category), source)]

    entries = []
    for link in discover_page_links(body, source):
        entries.append((make_extinf(channel_name or title_for(link), category), link))
    return entries


def main() -> int:
    try:
        sources = load_sources()
    except OSError as error:
        print(f"Cannot read {SOURCES_FILE}: {error}", file=sys.stderr)
        return 1

    if not sources:
        print("Add at least one source URL to sources.txt before running.", file=sys.stderr)
        return 1

    all_entries: list[tuple[str, str]] = []
    errors = []
    for source, channel_name, category in sources:
        try:
            found = collect(source, channel_name, category)
            all_entries.extend(found)
            print(f"{source}: found {len(found)} entr(y/ies)")
        except (HTTPError, URLError, TimeoutError, ValueError, OSError) as error:
            errors.append(f"{source}: {error}")
            print(f"Could not scan {source}: {error}", file=sys.stderr)

    # Never replace a previously published playlist with an empty result.
    if not all_entries:
        print("No playlist entries were collected; keeping the previous file.", file=sys.stderr)
        return 1

    deduped = list(dict.fromkeys(all_entries))
    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="\n") as output:
        output.write("#EXTM3U\n")
        for info, url in deduped:
            output.write(f"{info}\n{url}\n")

    print(f"Wrote {len(deduped)} entries to {OUTPUT_FILE}.")
    if errors:
        print(f"Some sources failed ({len(errors)}); successful sources were included.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

