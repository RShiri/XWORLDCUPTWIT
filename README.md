# World Cup 2026: match centre and xG lab

Every match of the 2026 World Cup, rebuilt from event data into an interactive site and a set of match infographics. The 2018 and 2022 tournaments are there too, measured with the same xG model.

**[Open the site](https://rshiri.github.io/XWORLDCUPTWIT/)** · [The final, Spain 1 Argentina 0](https://rshiri.github.io/XWORLDCUPTWIT/wc2026_dashboard/match.html?id=2026_07_19_Winner_SF_1_vs_Winner_SF_2) · [Do cooling breaks swing games?](https://rshiri.github.io/XWORLDCUPTWIT/wc2026_dashboard/index.html#breaks) · [More projects](https://rshiri.github.io/)

![Shot map of the final](wc2026_dashboard/og.png)

## What is in it

| | |
|---|---|
| Matches | 104 (2026), 64 (2022), 64 (2018) |
| Match page | xG race, win probability, shot map, pass explorer, pass network, average positions, and the build-up of every goal |
| xG model | logistic regression blended with gradient boosting, calibrated, trained on 77,627 shots from La Liga, the Premier League and this World Cup |
| xG quality, out of fold | ROC AUC 0.805, log loss 0.255, expected goals ÷ goals 1.00 |
| Downloads | CSV tables and one SQLite database |

## How it works

```mermaid
flowchart LR
  subgraph PC["Scrape PC, one scheduled task per match"]
    A["WhoScored<br/>event stream"] --> M["one JSON per match"]
    B["FotMob, SofaScore<br/>match stats"] --> M
    M --> R["PNG infographic"]
  end
  M --> C["builders (Python)"]
  X["xG and xA models<br/>xg_core_v3"] --> C
  C --> D["data.js, CSV, SQLite<br/>one file per match"]
  D --> S["static site<br/>GitHub Pages"]
  R --> S
  subgraph CI["GitHub Actions"]
    G["rebuild data from<br/>committed code"]
    T["bracket, identity<br/>and data checks"]
  end
  D -.-> G
  D -.-> T
```

There is no server. The builders write plain files and the browser draws every chart.

## What runs by itself

- **During the tournament**: a scheduled task fired three hours after each kick-off. It scraped the match, drew the infographic, rebuilt the data in a fresh clone and pushed one commit.
- **Knockout ties**: a fixture starts as slot codes such as `1A v 3CEFHI`. A resolver works out the two real teams from the group tables, FIFA's allocation of the third-placed teams and earlier results, then finds the match to scrape.
- **On GitHub**: a workflow rebuilds the dashboard data whenever a match file, a builder or a model changes, so an outdated machine cannot leave old numbers on the site.

## How it is tested

| Check | What it catches |
|---|---|
| `tests/test_bracket_parity.py` | the Python resolver and the site's bracket disagree, or a team appears twice in one round |
| `tools/check_2026_identity.py` | a code change alters any published 2026 file |
| `tests/test_site_data.py` | tables that do not add up to the results, CSV or SQLite that differ from the site, missing pages, model claims that do not match the model |

All three run on every pull request. The last one came from a real fault: Iran 2–2 New Zealand was scraped without its stage, so both teams were a game short in Group G, and the Power Rank tab stayed empty because it waits for complete groups.

## Run it

```bash
git clone https://github.com/RShiri/XWORLDCUPTWIT.git && cd XWORLDCUPTWIT
python -m http.server 8777        # then open http://localhost:8777/wc2026_dashboard/index.html
python tests/test_bracket_parity.py
python tests/test_site_data.py
pip install lightgbm numpy && python tools/check_2026_identity.py
```

The infographics need `pip install -r wc2026/requirements.txt`. Scraping works only from a home computer with Chrome.

## Where things are

| Folder | Holds |
|---|---|
| `wc2026/` | the match pipeline: scraper, renderer, publishing, knockout resolver |
| `wc2026_dashboard/` | the site, its builders and its generated data ([details](wc2026_dashboard/README.md)) |
| `xg_core_v3/` | the xG and xA models in use, scored with the standard library alone or with LightGBM |
| `tools/` | maintenance scripts and studies, such as the [cooling-break analysis](COOLING_BREAK_ANALYSIS.md) |
| `WorldCup2026/` | the published infographics |

## Limits

- xG does not see where the defenders and the goalkeeper stood, so the number for one match is noisy.
- Cooling breaks are detected from gaps in the event stream, not from an official list.
- 49 of the 104 matches also have FotMob's xG. The team charts average the two there and use only this model elsewhere.
- Formations, managers and referees are not in the data yet: the scraper learned to keep them only after the tournament.

Data: WhoScored, FotMob and SofaScore. A personal, non-commercial project, not connected to FIFA.
