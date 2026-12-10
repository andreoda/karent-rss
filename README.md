# KARENT RSS feed – automatic updater

This starter project builds an RSS 2.0 feed from https://karent.jp/album/ and refreshes it every six hours with GitHub Actions.

## Set it up (free with a public GitHub repository)

1. Create a new GitHub repository (for example `karent-rss`).
2. Upload the contents of this ZIP, keeping the `.github/workflows/update-feed.yml` path.
3. In the repository, open **Actions** and enable workflows if GitHub asks.
4. Open **Actions → Update KARENT RSS → Run workflow** once to create `feed.xml`.
5. Your feed URL will be:

   `https://raw.githubusercontent.com/YOUR-GITHUB-USERNAME/karent-rss/refs/heads/main/feed.xml`

   Replace `YOUR-GITHUB-USERNAME` and the repository name if you chose a different one.

The scheduled workflow checks KARENT every six hours and commits a refreshed `feed.xml` when its contents change. RSS readers can subscribe to the raw URL above.

## Notes

- The feed contains up to 40 albums currently linked from the KARENT album listing.
- Album pages are checked for title, creator (when identifiable), and release date.
- This is an unofficial feed. It depends on KARENT's public page structure; if that changes, the scraper may need adjustment.
- GitHub Actions scheduling is not exact to the minute and can be delayed by GitHub.
