"""Refresh the profile card from avish006's public LeetCode submission counts."""
import json
import re
import urllib.request
from pathlib import Path

CARD = Path(__file__).resolve().parents[1] / "assets/profile/leetcode.svg"
QUERY = """query Progress($name: String!) {
  matchedUser(username: $name) {
    submitStatsGlobal { acSubmissionNum { difficulty count } }
  }
}"""


def render_card(svg, rows):
    counts = {row["difficulty"]: row["count"] for row in rows}
    difficulties = ("All", "Easy", "Medium", "Hard")
    if any(type(counts.get(key)) is not int or counts[key] < 0 for key in difficulties):
        raise ValueError("Incomplete LeetCode difficulty counts")
    if counts["All"] != sum(counts[key] for key in difficulties[1:]):
        raise ValueError("LeetCode total and difficulties disagree")
    for difficulty in difficulties:
        element = "total" if difficulty == "All" else difficulty.lower()
        pattern = rf'(<tspan id="{element}">)[0-9,]+(</tspan>)'
        svg, matches = re.subn(pattern, lambda m: f"{m[1]}{counts[difficulty]:,}{m[2]}", svg)
        if matches != 1:
            raise ValueError(f"Expected one field for {difficulty}")
    return svg


def main():
    payload = json.dumps({"query": QUERY, "variables": {"name": "avish006"}}).encode()
    request = urllib.request.Request("https://leetcode.com/graphql/", data=payload, headers={
        "Content-Type": "application/json",
        "Referer": "https://leetcode.com/u/avish006/",
        "User-Agent": "avish006-profile/1.0",
    })
    with urllib.request.urlopen(request, timeout=25) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("LeetCode returned a GraphQL error")
    rows = result["data"]["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]
    original = CARD.read_text(encoding="utf-8")
    updated = render_card(original, rows)
    if original != updated:
        CARD.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
