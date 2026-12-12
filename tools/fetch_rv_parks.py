#!/usr/bin/env python3
"""Fetch RV park data from the official portal (web.rv-park.jp) into GeoJSON.

Usage:
  python3 tools/fetch_rv_parks.py                      # Kanto (7 prefectures)
  python3 tools/fetch_rv_parks.py --prefs 千葉県,東京都
  python3 tools/fetch_rv_parks.py --all                # all 666 facilities
  python3 tools/fetch_rv_parks.py --limit 5            # pilot run

Progress is cached per facility in `<out>.cache.jsonl` as each page is
fetched, so an interrupted run (this VM is replaced often) resumes where
it stopped. Pass --refresh to ignore the cache and re-fetch everything.

Output: rv-park.geojson at the repository root (FeatureCollection).
Each feature: Point geometry [lng, lat] taken from the Google Maps embed
on the facility page, plus properties:
  id, name, prefecture, address, fee_from (headline price, yen),
  fee_text (the site's own fee section, verbatim), power, trash,
  reserve_web / reserve_phone / reserve_mail, capacity, url, checked.

Re-running refreshes every field and the `checked` date, so the update
flow is: run this script, review the git diff, commit.
"""
import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from html import unescape

BASE = "https://web.rv-park.jp"
KANTO = ["茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県"]
ALL_PREFS = ["北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県",
             "茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県",
             "新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県",
             "静岡県", "愛知県", "三重県", "滋賀県", "京都府", "大阪府", "兵庫県",
             "奈良県", "和歌山県", "鳥取県", "島根県", "岡山県", "広島県", "山口県",
             "徳島県", "香川県", "愛媛県", "高知県", "福岡県", "佐賀県", "長崎県",
             "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
JST = timezone(timedelta(hours=9))


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def clean_text(fragment: str) -> str:
    fragment = re.sub(r"<br\s*/?>", "\n", fragment)
    fragment = re.sub(r"<[^>]+>", "", fragment)
    lines = [unescape(ln).strip() for ln in fragment.split("\n")]
    return "\n".join(ln for ln in lines if ln)


def collect_ids(pref: str, delay: float) -> list[int]:
    ids: list[int] = []
    seen: set[int] = set()
    page = 1
    while True:
        q = urllib.parse.urlencode({"pref": pref, "page": page})
        html = fetch(f"{BASE}/search?{q}")
        found = [int(x) for x in re.findall(r"/spaces/detail/(\d+)", html)]
        new = [i for i in dict.fromkeys(found) if i not in seen]
        if not new:
            break
        for i in new:
            seen.add(i)
            ids.append(i)
        page += 1
        time.sleep(delay)
    return ids


def parse_detail(space_id: int, html: str, checked: str) -> dict | None:
    m = re.search(r"maps/embed/v1/place\?key=[^&]+&q=([\d.]+),([\d.]+)", html)
    if not m:
        m = re.search(r"google\.com/maps\?ll=([\d.]+)%2C([\d.]+)", html)
    if not m:
        return None
    lat, lng = float(m.group(1)), float(m.group(2))

    def grab(pattern: str) -> str:
        mm = re.search(pattern, html, re.S)
        return clean_text(mm.group(1)) if mm else ""

    name = grab(r"<div class='title'>\s*(.*?)\s*</div>")
    pref = grab(r"<div class='pref-text'>\s*(.*?)\s*</div>")
    address = grab(r"<div class=\"mt-10\">\s*(〒.*?)\s*</div>")
    address = re.sub(r"^〒\S+　", "", address)

    fee_from = None
    mm = re.search(r"([\d,]+)<span class='unit'>円 〜", html)
    if mm:
        fee_from = int(mm.group(1).replace(",", ""))

    fee_text = ""
    mm = re.search(r"＜利用料金＞(.*?)(?:＜|$)", html, re.S)
    if mm:
        fee_text = clean_text(mm.group(1))

    capacity = None
    mm = re.search(r"<div class='count'>(\d+)<span", html)
    if mm:
        capacity = int(mm.group(1))

    def reserve(label: str) -> bool | None:
        mm = re.search(label + r"予約:\s*(◯|×)", html)
        if mm is None:
            return None
        return mm.group(1) == "◯"

    props = {
        "id": space_id,
        "name": name,
        "prefecture": pref,
        "address": address,
        "fee_from": fee_from,
        "fee_text": fee_text,
        "power": "/img/space/power.svg" in html,
        "trash": "/img/space/trash.svg" in html,
        "reserve_web": reserve("WEB"),
        "reserve_phone": reserve("電話"),
        "reserve_mail": reserve("メール"),
        "capacity": capacity,
        "url": f"{BASE}/spaces/detail/{space_id}",
        "checked": checked,
    }
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [lng, lat]},
        "properties": props,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefs", default=None, help="comma-separated prefectures")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--delay", type=float, default=1.0)
    ap.add_argument("--refresh", action="store_true",
                    help="ignore the per-facility cache and re-fetch all")
    ap.add_argument("--out", default="rv-park.geojson")
    args = ap.parse_args()

    prefs = ALL_PREFS if args.all else (
        args.prefs.split(",") if args.prefs else KANTO)
    checked = datetime.now(JST).strftime("%Y-%m-%d")

    all_ids: list[int] = []
    for pref in prefs:
        ids = collect_ids(pref, args.delay)
        print(f"{pref}: {len(ids)} facilities", flush=True)
        all_ids.extend(ids)
    all_ids = list(dict.fromkeys(all_ids))
    if args.limit:
        all_ids = all_ids[: args.limit]
    print(f"total to fetch: {len(all_ids)}", flush=True)

    cache_path = args.out + ".cache.jsonl"
    cached: dict[int, dict] = {}
    if not args.refresh:
        try:
            with open(cache_path, encoding="utf-8") as f:
                for line in f:
                    feat = json.loads(line)
                    cached[feat["properties"]["id"]] = feat
        except FileNotFoundError:
            pass
    if cached:
        print(f"cache: {len(cached)} facilities already fetched", flush=True)

    features, failures = [], []
    cache_file = open(cache_path, "a", encoding="utf-8")
    for n, sid in enumerate(all_ids, 1):
        if sid in cached:
            features.append(cached[sid])
            continue
        try:
            html = fetch(f"{BASE}/spaces/detail/{sid}")
            feat = parse_detail(sid, html, checked)
            if feat is None:
                failures.append((sid, "no coordinates"))
            else:
                features.append(feat)
                cache_file.write(json.dumps(feat, ensure_ascii=False) + "\n")
                cache_file.flush()
        except Exception as e:  # noqa: BLE001 - record and continue
            failures.append((sid, str(e)[:120]))
        if n % 20 == 0:
            print(f"  {n}/{len(all_ids)} done", flush=True)
        time.sleep(args.delay)
    cache_file.close()

    out = {"type": "FeatureCollection", "features": features}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"wrote {len(features)} features -> {args.out}")
    if failures:
        print(f"FAILURES ({len(failures)}):", file=sys.stderr)
        for sid, why in failures:
            print(f"  id={sid}: {why}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
