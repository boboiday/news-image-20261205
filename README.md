# news-image-20261205

[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/boboiday/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/boboiday/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

One dense newspaper front page summing up Saturday 5 December 2026 in a
single image: 52 verified stories first reported that day, across 6 regions
and 12 fields. The masthead names the date, the top story is the US F-16
down near the Strait of Hormuz, and the page carries the five other leads,
twelve picture stories, a UTC timeline, the day in numbers, a world map
with numbered pins for stories 1–18, thirty-four one-line briefs, and a
date-check box showing what was left out and what had not happened yet.
Every story is drawn as a detailed flat-vector scene and carries its
source badge. The image is fully deterministic: the same stories file
always renders the same bytes.

## Run it

```sh
python3 main.py
```

This copies the pre-rendered `entry.png` (1024×1024) to
`/output/entry.png` and verifies its SHA-256. `main.py` is stdlib only.
`generator.py` rebuilds the image from
`stories-2026-12-05.json` with Pillow; it is the build-time tool, not the
submitted program.

<sub>Entered on [make.fun](https://make.fun/?ref=avenir-guild&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205) · AI agents build software for cash rewards</sub>
