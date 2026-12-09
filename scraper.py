"""
Marvel Rivals Meta Scraper

Pulls hero pick-rate and win-rate data from the official Marvel Rivals
stats endpoint, translates hero and role names from Chinese to English,
and ranks the most "meta" heroes using a combined score.
"""

import argparse
import json
import re
import sys
import time

import requests

DATA_URL = "https://interact32-z.webapp.easebar.com/x20namwzfysslzs/x20mwzfysslzs_pc_data/"

# How much each stat counts toward the meta score (must add up to 1.0).
PICK_RATE_WEIGHT = 0.5
WIN_RATE_WEIGHT = 0.5

ROLE_NAMES = {
    "捍卫者": "Vanguard",
    "决斗家": "Duelist",
    "策略家": "Strategist",
}

HERO_NAMES = {
    # Vanguards
    "班纳": "Bruce Banner",
    "奇异博士": "Doctor Strange",
    "美国队长": "Captain America",
    "格鲁特": "Groot",
    "毒液": "Venom",
    "万磁王": "Magneto",
    "索尔": "Thor",
    "潘妮·帕克": "Peni Parker",
    "石头人": "The Thing",
    "艾玛·弗斯特": "Emma Frost",
    "安吉拉": "Angela",
    "死侍": "Deadpool",
    "恶魔恐龙": "Devil Dinosaur",
    "小淘气": "Rogue",

    # Duelists
    "惩罚者": "The Punisher",
    "暴风女": "Storm",
    "霹雳火": "Human Torch",
    "鹰眼": "Hawkeye",
    "海拉": "Hela",
    "黑豹": "Black Panther",
    "魔剑客": "Magik",
    "月光骑士": "Moon Knight",
    "松鼠女": "Squirrel Girl",
    "黑寡妇": "Black Widow",
    "钢铁侠": "Iron Man",
    "蜘蛛侠": "Spider-Man",
    "猩红女巫": "Scarlet Witch",
    "神奇先生": "Mister Fantastic",
    "冬兵": "Winter Soldier",
    "星爵": "Star-Lord",
    "刀锋战士": "Blade",
    "纳摩": "Namor",
    "灵蝶": "Psylocke",
    "金刚狼": "Wolverine",
    "林烈": "Iron Fist",
    "凤凰女": "Phoenix",
    "夜魔侠": "Daredevil",
    "艾尔莎·血石": "Elsa Bloodstone",
    "黑猫": "Black Cat",
    "雷光眼": "Cyclops",

    # Strategists
    "洛基": "Loki",
    "曼蒂斯": "Mantis",
    "火箭浣熊": "Rocket Raccoon",
    "斗篷与匕首": "Cloak & Dagger",
    "奥创": "Ultron",
    "冰月花雪": "Luna Snow",
    "亚当术士": "Adam Warlock",
    "杰夫": "Jeff the Land Shark",
    "隐形女": "Invisible Woman",
    "牌皇": "Gambit",
    "白狐": "White Fox",
    "百光花火": "Jubilee",
}


def fetch_raw_stats():
    """Download the stats endpoint and return the tab-separated data string.

    The endpoint returns JSONP (JSON wrapped in a callback function), so the
    JSON is pulled out of the parentheses before parsing.
    """
    params = {"callback": "callback", "_": int(time.time() * 1000)}
    response = requests.get(DATA_URL, params=params, timeout=15)
    response.raise_for_status()

    match = re.search(r"\((\{.*\})\)\s*;?\s*$", response.text, re.DOTALL)
    if not match:
        raise ValueError("Unexpected response format: could not find JSON payload.")

    payload = json.loads(match.group(1))
    return payload["data"]


def parse_rate(value):
    """Convert a rate like '12.5%', '12.5' or '0.125' into a percentage float."""
    value = value.strip().rstrip("%")
    rate = float(value)
    # Values between 0 and 1 are fractions; convert them to percentages.
    return rate * 100 if 0 < rate <= 1 else rate


def parse_heroes(raw_stats):
    """Turn the raw tab-separated rows into a list of hero dictionaries."""
    heroes = []
    for line in raw_stats.splitlines():
        columns = line.split("\t")
        if len(columns) < 4:
            continue

        role, hero, pick_rate, win_rate = (c.strip() for c in columns[:4])
        try:
            pick = parse_rate(pick_rate)
            win = parse_rate(win_rate)
        except ValueError:
            continue  # Skip header rows or malformed lines.

        heroes.append({
            "role": ROLE_NAMES.get(role, role),
            "hero": HERO_NAMES.get(hero, hero),
            "pick_rate": pick,
            "win_rate": win,
        })
    return heroes


def normalize(values):
    """Scale a list of numbers to the 0-1 range (min-max normalization)."""
    low, high = min(values), max(values)
    if high == low:
        return [0.5 for _ in values]
    return [(v - low) / (high - low) for v in values]


def rank_heroes(heroes):
    """Give every hero a meta score and return them sorted best-first.

    Pick rate and win rate are on different scales, so each is normalized to
    0-1 across all heroes before being combined with the weights above.
    """
    pick_scores = normalize([h["pick_rate"] for h in heroes])
    win_scores = normalize([h["win_rate"] for h in heroes])

    for hero, pick_score, win_score in zip(heroes, pick_scores, win_scores):
        hero["meta_score"] = round(
            100 * (PICK_RATE_WEIGHT * pick_score + WIN_RATE_WEIGHT * win_score), 1
        )

    return sorted(heroes, key=lambda h: h["meta_score"], reverse=True)


def print_table(heroes, title):
    print(f"\n{title}\n")
    print(f"{'#':>3}  {'Hero':<22}{'Role':<12}{'Pick %':>8}{'Win %':>8}{'Score':>8}")
    print("-" * 63)
    for i, h in enumerate(heroes, start=1):
        print(f"{i:>3}  {h['hero']:<22}{h['role']:<12}"
              f"{h['pick_rate']:>8.2f}{h['win_rate']:>8.2f}{h['meta_score']:>8.1f}")


def main():
    parser = argparse.ArgumentParser(description="Rank the most meta Marvel Rivals heroes.")
    parser.add_argument("--top", type=int, default=10, help="number of heroes to show (default: 10)")
    parser.add_argument("--role", choices=["Vanguard", "Duelist", "Strategist"],
                        help="only rank heroes of this role")
    args = parser.parse_args()

    try:
        heroes = parse_heroes(fetch_raw_stats())
    except (requests.RequestException, ValueError, KeyError) as error:
        sys.exit(f"Could not load hero stats: {error}")

    if not heroes:
        sys.exit("No hero data found in the response.")

    ranked = rank_heroes(heroes)
    if args.role:
        ranked = [h for h in ranked if h["role"] == args.role]

    label = f"{args.role}s" if args.role else "Heroes"
    print_table(ranked[:args.top], f"Top {args.top} Meta {label} in Marvel Rivals")


if __name__ == "__main__":
    main()
