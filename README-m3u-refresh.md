# Personal M3U refresh

`playlist.m3u` is built from the direct stream URLs listed in `sources.txt`. GitHub Actions refreshes it every ten minutes and replaces the same file when its contents change. Editing `sources.txt` triggers an immediate refresh as well. You can also start a run manually from **Actions → Refresh Personal M3U → Run workflow**.

The repository is public, so both the source URLs and resulting playlist are public. The raw playlist URL is:

https://raw.githubusercontent.com/reelman543/Eskesk/main/playlist.m3u

In `sources.txt`, put a channel name on the line before its URL, or use `Channel name | URL`. The generated M3U uses that name in its `#EXTINF` entry. If you leave the name blank, the source host is used.

The playlist URL for Televizio is the raw file link above; the GitHub `blob` page is an HTML viewer.
