"""Writes sample.json, the made-up player shown when the live service is down."""

import json
import random
from datetime import date, timedelta
from pathlib import Path

rng = random.Random(7)
start = date(2026, 11, 23)
days = []
for offset in range(30):
    attacks = rng.choice([0, 2, 4, 6, 9])
    days.append(
        {
            "from": f"{start + timedelta(offset)}T00:00:00.000Z",
            "gold": str(attacks * rng.randint(500_000, 900_000)),
            "elixir": str(attacks * rng.randint(500_000, 900_000)),
            "darkElixir": str(attacks * rng.randint(4_000, 9_000)),
            "donated": str(rng.choice([0, 40, 120, 260])),
            "farmingAttacks": attacks,
            "rankedAttacks": 0,
            "legendAttacks": 0,
        }
    )
fields = ("gold", "elixir", "darkElixir", "donated")
activity = {field: str(sum(int(day[field]) for day in days)) for field in fields}
activity |= {
    "farmingAttacks": sum(day["farmingAttacks"] for day in days),
    "rankedAttacks": 0,
    "legendAttacks": 0,
    "days": days,
}
wars = [
    {
        "endTime": f"202612{day}T180000.000Z",
        "clan": {"name": "Sample Clan", "stars": ours, "destructionPercentage": 90 + ours / 10},
        "opponent": {"name": rival, "stars": theirs, "destructionPercentage": 88 + theirs / 10},
        "attacks": [{"stars": s} for s in hits],
    }
    for day, rival, ours, theirs, hits in (
        ("18", "Example Raiders", 44, 41, (3, 3)),
        ("14", "Placeholder Pack", 39, 42, (2, 3)),
        ("10", "Test Village", 45, 30, (3, 2)),
    )
]
sample = {
    "profile": {
        "name": "Sample Chief",
        "tag": "#SAMPLE",
        "townHallLevel": 16,
        "leagueTier": {"name": "Titan League 25"},
        "clan": {"name": "Sample Clan"},
    },
    "activity": activity,
    "wars": wars,
    "clans": [
        {"clan": {"name": "Sample Clan"}, "minutes": 820_000},
        {"clan": {"name": "Example Raiders"}, "minutes": 210_000},
        {"clan": {"name": "Test Village"}, "minutes": 64_000},
    ],
}
target = Path(__file__).resolve().parents[1] / "sample.json"
target.write_text(json.dumps(sample, indent=1), "utf-8")
