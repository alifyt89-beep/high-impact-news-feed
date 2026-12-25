import json
import urllib.request
from datetime import datetime, timezone

FEED_URL = "https://faireconomy.media"
OUTPUT_PATH = "data/high_impact_news.json"


def main():
    req = urllib.request.Request(
        FEED_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; EconomicCalendarBot/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        raw_data = json.loads(response.read().decode("utf-8"))

    high_impact = []
    for item in raw_data:
        if item.get("impact") != "High":
            continue

        date_str = item.get("date", "")
        release_dt = datetime.fromisoformat(date_str)
        release_utc = release_dt.astimezone(timezone.utc)

        high_impact.append(
            {
                "title": item.get("title", "").strip(),
                "country": item.get("country", "").strip(),
                "impact": item.get("impact", "").strip(),
                "date_raw": date_str,
                "release_utc": release_utc.isoformat(),
                "release_epoch_ms": int(release_utc.timestamp() * 1000),
                "forecast": item.get("forecast", ""),
                "previous": item.get("previous", ""),
            }
        )

    high_impact.sort(key=lambda x: x["release_epoch_ms"])

    payload = {
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_high_impact": len(high_impact),
        "events": high_impact,
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Saved {len(high_impact)} high-impact events to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
