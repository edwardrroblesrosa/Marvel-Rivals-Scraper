# Marvel Rivals Meta Scraper

A Python command-line tool that pulls live hero statistics from the official Marvel Rivals stats site, translates them from Chinese to English, and ranks the top 10 most "meta" heroes based on pick rate and win rate.

<!-- TODO: Replace with a screenshot of the terminal output. Save it as docs/screenshot.png, then delete this comment's first and last lines to show it.
![Example output](docs/screenshot.png)
-->

## Features

- **Live data:** fetches current pick-rate and win-rate stats from the official Marvel Rivals data endpoint
- **Translation:** maps all Chinese hero and role names to their English names
- **Meta ranking:** combines pick rate and win rate into a single 0–100 meta score
- **Filters:** show any number of heroes, or rank only Vanguards, Duelists or Strategists

## How the meta score works

Pick rate shows how popular a hero is, and win rate shows how effective they are. Because the two stats are on very different scales, each one is normalized to a 0–1 range across all heroes, then combined:

```
meta score = 100 × (0.5 × normalized pick rate + 0.5 × normalized win rate)
```

A hero that is both heavily picked and winning often scores close to 100. The weights are constants at the top of `scraper.py` and can be adjusted.

## Getting started

**Requirements:** Python 3.9+

```bash
git clone https://github.com/edwardrroblesrosa/Marvel-Rivals-Scraper.git
cd Marvel-Rivals-Scraper
pip install -r requirements.txt
```

## Usage

```bash
# Top 10 heroes overall
python scraper.py

# Top 5 Strategists
python scraper.py --top 5 --role Strategist
```

Example output (sample data):

```
Top 10 Meta Heroes in Marvel Rivals

  #  Hero                  Role          Pick %   Win %   Score
---------------------------------------------------------------
  1  Hela                  Duelist        20.10   49.00    62.5
  2  Jeff the Land Shark   Strategist     15.00   50.50    57.0
  ...
```

## How it works

1. **Fetch:** the stats endpoint returns JSONP (JSON wrapped in a JavaScript callback), so a regular expression extracts the JSON payload.
2. **Parse:** each row of tab-separated data is split into role, hero, pick rate and win rate, and the names are translated with a lookup dictionary.
3. **Rank:** the stats are normalized and combined into a meta score, then sorted from highest to lowest.

## Built with

- Python
- [Requests](https://requests.readthedocs.io/) for HTTP
- `re` and `json` for parsing JSONP responses

## Future improvements

- Break rankings down by competitive rank tier
- Export results to CSV
- Track how the meta changes from season to season

## Disclaimer

This is an unofficial fan project and is not affiliated with Marvel or NetEase Games. Hero data belongs to its respective owners.
