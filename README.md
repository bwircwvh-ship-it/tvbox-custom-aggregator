# Custom TVBox / 影视仓 single-config aggregator

This repository template tries to fetch each URL in `sources.txt`, merges `sites` into `output/config.json`, deduplicates identical site objects, and merges `parses`, `lives`, and `rules` lists. It keeps the first URL (`https://9280.kstore.vip/newwex.json`) as the base config.

## Publish your own config URL
1. Create a **public** repository on GitHub.
2. Upload all files in this folder (including the `.github` folder) to the repository's `main` branch.
3. Open **Actions** and run **Build custom TVBox single config** once.
4. If the run succeeds, the config URL will be `https://raw.githubusercontent.com/YOURNAME/YOURREPO/main/output/config.json`.
5. Check `output/status.json` for failed URLs and counts.

## Important limitations
- This is a best-effort aggregator, not a guarantee that all sites work. Some links may be webpages, multi-repo manifests, unavailable endpoints, or incompatible config formats.
- Global root-level `spider` / `ext` settings cannot safely be merged by simply overwriting one source with another. The script preserves the base config's global settings and keeps site-level fields intact. Test playback and inspect failures before relying on it.
- Review source URLs and code before running. Public config sources may change or disappear at any time.
