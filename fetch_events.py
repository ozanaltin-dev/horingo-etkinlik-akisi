"""Test için Biletix'in herkese açık etkinlik listesinden şehir etkinliklerini çeker.

Yalnızca test dönemi içindir. Bilet firmalarıyla anlaşma yapılınca bu betik
kapatılır, uygulama backend'in /events ucuna bağlanır.

Kullanım: python fetch_events.py [--city denizli] [--out public/events-denizli.json]
Yalnızca Python standart kütüphanesini kullanır.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SITEMAP_URL = "https://www.biletix.com/wbtxapi/api/v1/siteMap/event"
USER_AGENT = "HoringoEventTest/1.0 (+https://horingo.com)"
REQUEST_DELAY_SECONDS = 1.5  # siteyi yormamak için sayfalar arası bekleme
MAX_EVENTS = 150

# Biletix adresindeki tür önekinden uygulamadaki kategoriye.
CATEGORY_BY_PREFIX = {
    "music": "Konser",
    "family": "Çocuk",
    "sport": "Spor",
    "art": "Sahne",
    "other": "Diğer",
}
# Sayfadaki schema.org türü daha kesin bilgi verirse onu kullan.
CATEGORY_BY_SCHEMA_TYPE = {
    "MusicEvent": "Konser",
    "TheaterEvent": "Sahne",
    "ComedyEvent": "Sahne",
    "DanceEvent": "Sahne",
    "ChildrensEvent": "Çocuk",
    "SportsEvent": "Spor",
    "ExhibitionEvent": "Sergi",
    "FoodEvent": "Gastronomi",
    "EducationEvent": "Atölye",
}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def city_event_urls(city: str) -> list[str]:
    xml = fetch(SITEMAP_URL)
    urls = re.findall(r"<loc>([^<]+)</loc>", xml)
    suffix = f"-{city.lower()}"
    return [u for u in urls if u.lower().endswith(suffix)]


def parse_event(url: str, html: str) -> dict | None:
    for block in re.findall(
        r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S
    ):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if not isinstance(item, dict) or "startDate" not in item:
                continue
            return build_event(url, item)
    return None


def build_event(url: str, item: dict) -> dict:
    match = re.search(r"/etkinlik/([A-Z0-9]+)/[^/]+/[^/]+/([a-z]+)-", url)
    event_id = match.group(1) if match else url
    prefix = match.group(2) if match else "other"
    schema_type = item.get("@type", "")
    category = CATEGORY_BY_SCHEMA_TYPE.get(
        schema_type, CATEGORY_BY_PREFIX.get(prefix, "Diğer")
    )

    location = item.get("location") or {}
    address = location.get("address") or {}
    geo = location.get("geo") or {}
    offers = item.get("offers") or {}
    if isinstance(offers, list):
        offers = offers[0] if offers else {}

    return {
        "id": f"biletix-{event_id}",
        "title": item.get("name", "").strip(),
        "category": category,
        "startDate": item.get("startDate"),
        "endDate": item.get("endDate"),
        "venue": location.get("name"),
        "district": (address.get("streetAddress") or "").title() or None,
        "city": address.get("addressLocality"),
        "lat": geo.get("latitude"),
        "lng": geo.get("longitude"),
        "imageUrl": item.get("image"),
        "price": offers.get("price"),
        "currency": offers.get("priceCurrency"),
        "ticketUrl": offers.get("url") or url,
        "source": "biletix",
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="denizli")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    out = Path(args.out or f"public/events-{args.city.lower()}.json")

    urls = city_event_urls(args.city)[:MAX_EVENTS]
    print(f"{len(urls)} etkinlik adresi bulundu ({args.city})")

    now = datetime.now(timezone.utc)
    events: list[dict] = []
    for i, url in enumerate(urls, 1):
        try:
            event = parse_event(url, fetch(url))
        except Exception as exc:  # tek sayfa hatası bütün işi durdurmasın
            print(f"  atlandı: {url} ({exc})")
            event = None
        if event and event["startDate"]:
            start = datetime.fromisoformat(event["startDate"])
            if start >= now:
                events.append(event)
        if i < len(urls):
            time.sleep(REQUEST_DELAY_SECONDS)

    # Biletix aynı etkinliği birden çok adresle listeleyebiliyor.
    unique: dict[tuple, dict] = {}
    for event in events:
        key = (event["title"].casefold(), event["startDate"], event["venue"])
        unique.setdefault(key, event)
    events = sorted(unique.values(), key=lambda e: e["startDate"])
    if not events and out.exists():
        print("Hiç etkinlik okunamadı; eski dosya korunuyor.")
        return 1

    if out.exists():
        try:
            previous = json.loads(out.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            previous = {}
        if previous.get("events") == events:
            print("Etkinlikler değişmedi; dosya aynen kaldı.")
            return 0

    payload = {
        "city": args.city.capitalize(),
        "source": "biletix",
        "note": "Yalnızca test içindir.",
        "updatedAt": now.isoformat(timespec="seconds"),
        "count": len(events),
        "events": events,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(events)} yaklaşan etkinlik yazıldı: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
