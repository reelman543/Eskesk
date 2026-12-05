# Personal M3U refresh

`playlist.m3u` is built from the direct stream URLs listed in `sources.txt`. GitHub Actions refreshes it every ten minutes and replaces the same file when its contents change. You can also start a run manually from **Actions → Refresh Personal M3U → Run workflow**.

The repository is public, so both the source URLs and resulting playlist are public. The raw playlist URL is:

https://raw.githubusercontent.com/reelman543/abuze/main/playlist.m3u

The existing `iptv.m3u` and its scheduled build are separate and are not changed by this workflow.
