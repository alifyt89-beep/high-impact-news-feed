import json
import os
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

JSON_URL = "https://faireconomy.media"
XML_URL = "https://faireconomy.media"
OUTPUT_PATH = "data/high_impact_news.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, application/xml, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://forexfactory.com",
}


def fetch_url(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8-sig")


def parse_json_feed(raw_text: str) -> list:
    raw_data = json.loads(raw_text)
    events = []
    for item in raw_data:
        if str(item.get("impact", "")).strip().lower() != "high":
            continue

        date_str = str(item.get("date", "")).strip()
        if not date_str:
            continue

        release_dt = datetime.fromisoformat(date_str)
        release_utc = release_dt.astimezone(timezone.utc)

        events.append(
            {
                "title": str(item.get("title", "")).strip(),
                "country": str(item.get("country", "")).strip(),
                "impact": "High",
                "date_raw": date_str,
                "release_utc": release_utc.isoformat(),
                "release_epoch_ms": int(release_utc.timestamp() * 1000),
                "forecast": str(item.get("forecast", "")).strip(),
                "previous": str(item.get("previous", "")).strip(),
            }
        )
    return events


def parse_xml_feed(raw_text: str) -> list:
    root = ET.fromstring(raw_text)
    events = []
    for item in root.findall("event"):
        impact = (item.findtext("impact") or "").strip()
        if impact.lower() != "high":
            continue

        date_part = (item.findtext("date") or "").strip()
        time_part = (item.findtext("time") or "").strip()
        if not date_part or not time_part or "day" in time_part.lower() or "tentative" in time_part.lower():
            continue

        dt_naive = datetime.strptime(f"{date_part} {time_part}", "%m-%d-%Y %I:%M%p")
        release_utc = dt_naive.replace(tzinfo=timezone.utc)

        events.append(
            {
                "title": (item.findtext("title") or "").strip(),
                "country": (item.findtext("country") or "").strip(),
                "impact": "High",
                "date_raw": release_utc.isoformat(),
                "release_utc": release_utc.isoformat(),
                "release_epoch_ms": int(release_utc.timestamp() * 1000),
                "forecast": (item.findtext("forecast") or "").strip(),
                "previous": (item.findtext("previous") or "").strip(),
            }
        )
    return events


def main():
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    high_impact = []

    try:
        print(f"Fetching JSON feed: {JSON_URL}")
        text = fetch_url(JSON_URL)
        high_impact = parse_json_feed(text)
    except Exception as json_err:
        print(f"JSON feed gagal ({type(json_err).__name__}: {json_err}), mencoba XML feed...")
        try:
            text = fetch_url(XML_URL)
            high_impact = parse_xml_feed(text)
        except Exception as xml_err:
            print(f"XML feed juga gagal ({type(xml_err).__name__}: {xml_err})")
            raise

    high_impact.sort(key=lambda x: x["release_epoch_ms"])

    payload = {
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_high_impact": len(high_impact),
        "events": high_impact,
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Berhasil menyimpan {len(high_impact)} event High Impact ke {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
