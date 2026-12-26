# Old World Codex

**[Player questions for 1.44.81](Player-questions-1.44.81.md)** covers Court warnings, Vampire desks, Authority, watch orders, Skaven heirs, research recovery, map size and provinces.

[Read the Songs of Warhammer player wiki](https://songs-of-warhammer.onrender.com/) · [Suggest an edit](https://songs-of-warhammer.onrender.com/contribute/) · [Get the mod on Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3488511597)

This is a versioned player guide to Songs of Warhammer for Songs of Syx. Browse the founding cultures, trace ingredients through workshops, plan a ruler’s talents, look up a case, or reveal a dungeon map when you want a hint. Check the version on the page against your game.

## Corrections

Anyone with a GitHub account can [open an issue](https://github.com/AttiHub/Songs-of-Warhammer-Wiki/issues/new). The suggestion form in the wiki prepares a draft with the affected page and version. You get to read it before submitting. Describe the result you saw, the founder and campaign, and the shortest steps to reproduce it. Leave out personal information, machine paths, account details and private saves. Issues are public.

Maintainers check suggestions against the matching release, then publish reviewed corrections. An issue cannot edit the wiki automatically. Please keep discussions focused on information useful to players.

## Build and verify locally

Use Python 3.10 or newer. No packages, game installation, account or access key is required.

```sh
python3 build.py
python3 verify.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open http://127.0.0.1:8000/ in your browser. Use a fresh output directory for release builds. The files under `articles/` are reviewed player-facing records with stable URLs, headings, summaries, search aliases and preformatted content. The build produces HTML, a local search index, section lists and a sitemap in `site/`. Only `site/` is served. Search and bookmarks work on the reader’s device.

## Credits

An independent fan reference for Atticus’s Songs of Warhammer mod. Songs of Syx is by Gamatron. Warhammer belongs to Games Workshop. Game artwork and names belong to their respective rights holders. The wiki cover was created with image generation. Cinzel and Source Sans 3 are included with their SIL Open Font Licenses under `public/type/`. The site uses smaller web subsets named Codex Capitals and Codex Text. The original fonts and licence notices remain available in the same directory.

