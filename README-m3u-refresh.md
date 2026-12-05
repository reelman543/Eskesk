# Personal M3U refresh

`playlist.m3u` is built from the direct stream URLs listed in `sources.txt`. GitHub Actions refreshes it every ten minutes and replaces the same file when its contents change. Editing `sources.txt` triggers an immediate refresh as well. You can also start a run manually from **Actions → Refresh Personal M3U → Run workflow**.

The repository is public, so both the source URLs and resulting playlist are public. The raw playlist URL is:

https://raw.githubusercontent.com/reelman543/Eskesk/main/playlist.m3u

In `sources.txt`, use `Category | Channel name | URL`, or put `Category | Channel name` on the line before the URL. The category becomes M3U's `group-title`, so Televizio groups the channels. You can leave out the category or use only a channel name.

The playlist URL for Televizio is the raw file link above; the GitHub `blob` page is an HTML viewer.
