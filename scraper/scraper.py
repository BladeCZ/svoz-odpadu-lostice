#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper kalendáře svozu odpadu a komunálních služeb města Loštice
Zdroj: https://www.mu-lostice.cz/obcan/komunalni-sluzby/
"""

import csv
import datetime
import hashlib
import html as html_lib
import json
import os
import re
import urllib.request
from typing import Dict, List, Any

BASE_URL = "https://www.mu-lostice.cz/obcan/komunalni-sluzby/"
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")

# Výchozí přehled všech typů událostí z rozbalovacího seznamu "Filtr" na webu města Loštice
DEFAULT_WASTE_TYPES = [
    {
        "id": "7",
        "name": "Svoz směsného komunálního odpadu - 14 denní interval svozu SKO",
        "shortName": "Komunální odpad (14 dní)",
        "color": "#00aeef",
        "category": "sko_14",
        "defaultNotify": True,
        "isCollection": True,
    },
    {
        "id": "12",
        "name": "Svoz směsného komunálního odpadu - 28 denní interval svozu SKO",
        "shortName": "Komunální odpad (28 dní)",
        "color": "#fdc68c",
        "category": "sko_28",
        "defaultNotify": False,
        "isCollection": True,
    },
    {
        "id": "2",
        "name": "Pytlový sběr plastů",
        "shortName": "Plasty (pytlový sběr)",
        "color": "#ffff00",
        "category": "plast",
        "defaultNotify": True,
        "isCollection": True,
    },
    {
        "id": "10",
        "name": "Svoz bioodpadu interval 14 dnů",
        "shortName": "Bioodpad (14 dní)",
        "color": "#ff0000",
        "category": "bio_14",
        "defaultNotify": True,
        "isCollection": True,
    },
    {
        "id": "11",
        "name": "Svoz bioodpadu interval 28 dnů",
        "shortName": "Bioodpad (28 dní)",
        "color": "#37b44a",
        "category": "bio_28",
        "defaultNotify": False,
        "isCollection": True,
    },
    {
        "id": "8",
        "name": "Svoz bioodpadu",
        "shortName": "Bioodpad",
        "color": "#8b5e3c",
        "category": "bio",
        "defaultNotify": True,
        "isCollection": True,
    },
    {
        "id": "3",
        "name": "Sběr potravinářských olejů",
        "shortName": "Potravinářské oleje",
        "color": "#ed008c",
        "category": "oleje",
        "defaultNotify": True,
        "isCollection": True,
    },
    {
        "id": "13",
        "name": "Gastro odpad",
        "shortName": "Gastro odpad",
        "color": "#7c4900",
        "category": "gastro",
        "defaultNotify": False,
        "isCollection": True,
    },
    {
        "id": "9",
        "name": "Velkoobjemové kontejnery na listí",
        "shortName": "Kontejnery na listí",
        "color": "#6aa84f",
        "category": "listi",
        "defaultNotify": True,
        "isCollection": True,
    },
    {
        "id": "14",
        "name": "Likvidace větví z jarního ořezu stromů",
        "shortName": "Likvidace větví",
        "color": "#38761d",
        "category": "vetve",
        "defaultNotify": True,
        "isCollection": True,
    },
    {
        "id": "4",
        "name": "Provozní doba sběrného dvora",
        "shortName": "Sběrný dvůr (Po, St)",
        "color": "#333333",
        "category": "sberny_dvur",
        "defaultNotify": False,
        "isCollection": False,
    },
    {
        "id": "6",
        "name": "Provozní doba sběrného dvora víkend",
        "shortName": "Sběrný dvůr (Víkend)",
        "color": "#555555",
        "category": "sberny_dvur_vikend",
        "defaultNotify": False,
        "isCollection": False,
    },
]

DEFAULT_PLACES = [
    {"id": "2", "name": "Loštice"},
    {"id": "5", "name": "Žádlovice a Vlčice"},
    {"id": "6", "name": "Sídliště"},
    {"id": "8", "name": "ulice Sokolská"},
    {"id": "3", "name": "ulice Moravičanská"},
    {"id": "4", "name": "ulice Olomoucká"},
    {"id": "7", "name": "ulice Ke Koupališti"},
]


# Oficiální celoroční harmonogram města Loštice pro rok 2027
# Zdroj: https://www.mu-lostice.cz/obcan/komunalni-odpad/kalendar-svozu-odpadu-na-rok-2027-zkracena-verze-pro-tisk-3516cs.html (Kalendář odpady_2027.pdf)
OFFICIAL_2027_PDF_EVENTS = [
    {
        "wasteTypeId": "7",
        "wasteTypeName": "Svoz směsného komunálního odpadu - 14 denní interval svozu SKO",
        "shortName": "Komunální odpad (14 dní)",
        "description": "Svoz směsného komunálního odpadu - 14 denní interval svozu SKO",
        "places": ["Loštice"],
        "color": "#00aeef",
        "isCollection": True,
        "dates": [
            "2027-01-12", "2027-01-26", "2027-02-09", "2027-02-23",
            "2027-03-09", "2027-03-23", "2027-04-06", "2027-04-20",
            "2027-05-04", "2027-05-18", "2027-06-01", "2027-06-15",
            "2027-06-29", "2027-07-13", "2027-07-27", "2027-08-10",
            "2027-08-24", "2027-09-07", "2027-09-21", "2027-10-05",
            "2027-10-19", "2027-11-02", "2027-11-16", "2027-11-30",
            "2027-12-14", "2027-12-28",
        ],
    },
    {
        "wasteTypeId": "12",
        "wasteTypeName": "Svoz směsného komunálního odpadu - 28 denní interval svozu SKO",
        "shortName": "Komunální odpad (28 dní)",
        "description": "Svoz směsného komunálního odpadu - 28 denní interval svozu SKO",
        "places": ["Loštice", "Žádlovice a Vlčice"],
        "color": "#fdc68c",
        "isCollection": True,
        "dates": [
            "2027-01-12", "2027-02-09", "2027-03-09", "2027-04-06",
            "2027-05-04", "2027-06-01", "2027-06-29", "2027-07-27",
            "2027-08-24", "2027-09-21", "2027-10-19", "2027-11-16",
            "2027-12-14",
        ],
    },
    {
        "wasteTypeId": "2",
        "wasteTypeName": "Pytlový sběr plastů",
        "shortName": "Plasty (pytlový sběr)",
        "description": "Pytlový sběr plastů, plechových obalů a jedlého oleje (vždy první středu v měsíci)",
        "places": ["Loštice"],
        "color": "#ffff00",
        "isCollection": True,
        "dates": [
            "2027-01-06", "2027-02-03", "2027-03-03", "2027-04-07",
            "2027-05-05", "2027-06-02", "2027-07-07", "2027-08-04",
            "2027-09-01", "2027-10-06", "2027-11-03", "2027-12-01",
        ],
    },
    {
        "wasteTypeId": "3",
        "wasteTypeName": "Sběr potravinářských olejů",
        "shortName": "Potravinářské oleje",
        "description": "Potravinářské oleje je možno v uzavřené nádobě postavit k pytlovému sběru odpadů",
        "places": ["Loštice"],
        "color": "#ed008c",
        "isCollection": True,
        "dates": [
            "2027-01-06", "2027-02-03", "2027-03-03", "2027-04-07",
            "2027-05-05", "2027-06-02", "2027-07-07", "2027-08-04",
            "2027-09-01", "2027-10-06", "2027-11-03", "2027-12-01",
        ],
    },
    {
        "wasteTypeId": "10",
        "wasteTypeName": "Svoz bioodpadu interval 14 dnů",
        "shortName": "Bioodpad (14 dní)",
        "description": "Svoz bioodpadu interval 14 dnů",
        "places": ["Loštice", "Žádlovice a Vlčice"],
        "color": "#ff0000",
        "isCollection": True,
        "dates": [
            "2027-01-27", "2027-02-24", "2027-03-24", "2027-04-07",
            "2027-04-21", "2027-05-05", "2027-05-19", "2027-06-02",
            "2027-06-16", "2027-06-30", "2027-07-14", "2027-07-28",
            "2027-08-11", "2027-08-25", "2027-09-08", "2027-09-22",
            "2027-10-06", "2027-10-20", "2027-11-03", "2027-12-01",
        ],
    },
    {
        "wasteTypeId": "11",
        "wasteTypeName": "Svoz bioodpadu interval 28 dnů",
        "shortName": "Bioodpad (28 dní)",
        "description": "Svoz bioodpadu interval 28 dnů",
        "places": ["Loštice", "Žádlovice a Vlčice"],
        "color": "#37b44a",
        "isCollection": True,
        "dates": [
            "2027-01-27", "2027-02-24", "2027-03-24", "2027-04-21",
            "2027-05-19", "2027-06-16", "2027-07-14", "2027-08-11",
            "2027-09-08", "2027-10-06", "2027-11-03", "2027-12-01",
        ],
    },
    {
        "wasteTypeId": "4",
        "wasteTypeName": "Provozní doba sběrného dvora",
        "shortName": "Sběrný dvůr (Po, St)",
        "description": "Pondělí od 10:00 do 12:00 a od 13:00 do 17:00 hod.\nStředa od 13:00 hod. do 17:00 hod.",
        "places": ["ulice Moravičanská"],
        "color": "#333333",
        "isCollection": False,
        "dates": [
            "2027-01-04", "2027-01-06", "2027-01-11", "2027-01-13",
            "2027-01-18", "2027-01-20", "2027-01-25", "2027-01-27",
            "2027-02-01", "2027-02-03", "2027-02-08", "2027-02-10",
            "2027-02-15", "2027-02-17", "2027-02-22", "2027-02-24",
            "2027-03-01", "2027-03-03", "2027-03-08", "2027-03-10",
            "2027-03-15", "2027-03-17", "2027-03-22", "2027-03-24",
            "2027-03-31", "2027-04-05", "2027-04-07", "2027-04-12",
            "2027-04-14", "2027-04-19", "2027-04-21", "2027-04-26",
            "2027-04-28", "2027-05-03", "2027-05-05", "2027-05-10",
            "2027-05-12", "2027-05-17", "2027-05-19", "2027-05-24",
            "2027-05-26", "2027-05-31", "2027-06-02", "2027-06-07",
            "2027-06-09", "2027-06-14", "2027-06-16", "2027-06-21",
            "2027-06-23", "2027-06-28", "2027-06-30", "2027-07-07",
            "2027-07-12", "2027-07-14", "2027-07-19", "2027-07-21",
            "2027-07-26", "2027-07-28", "2027-08-02", "2027-08-04",
            "2027-08-09", "2027-08-11", "2027-08-16", "2027-08-18",
            "2027-08-23", "2027-08-25", "2027-08-30", "2027-09-01",
            "2027-09-06", "2027-09-08", "2027-09-13", "2027-09-15",
            "2027-09-20", "2027-09-22", "2027-09-27", "2027-09-29",
            "2027-10-04", "2027-10-06", "2027-10-11", "2027-10-13",
            "2027-10-18", "2027-10-20", "2027-10-25", "2027-10-27",
            "2027-11-01", "2027-11-03", "2027-11-08", "2027-11-10",
            "2027-11-15", "2027-11-22", "2027-11-24", "2027-11-29",
            "2027-12-01", "2027-12-06", "2027-12-08", "2027-12-13",
            "2027-12-15", "2027-12-20", "2027-12-22", "2027-12-27",
            "2027-12-29",
        ],
    },
    {
        "wasteTypeId": "6",
        "wasteTypeName": "Provozní doba sběrného dvora víkend",
        "shortName": "Sběrný dvůr (Víkend)",
        "description": "Sobota od 08:00 do 12:00 hod. (lichý týden)",
        "places": ["ulice Moravičanská"],
        "color": "#555555",
        "isCollection": False,
        "dates": [
            "2027-01-09", "2027-01-23", "2027-02-06", "2027-02-20",
            "2027-03-06", "2027-03-20", "2027-04-03", "2027-04-17",
            "2027-05-15", "2027-05-29", "2027-06-12", "2027-06-26",
            "2027-07-10", "2027-07-24", "2027-08-07", "2027-08-21",
            "2027-09-04", "2027-09-18", "2027-10-02", "2027-10-16",
            "2027-10-30", "2027-11-13", "2027-11-27", "2027-12-11",
        ],
    },
]


def fetch_html(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SvozOdpaduLostice/1.0"
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def normalize_color(raw_color: str) -> str:
    c = raw_color.strip().lower()
    if re.match(r"^#[0-9a-f]{3}$", c):
        return "#" + "".join(ch * 2 for ch in c[1:])
    if re.match(r"^#[0-9a-f]{6}$", c):
        return c
    return "#00aeef"


def clean_text(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw)
    txt = html_lib.unescape(txt)
    txt = re.sub(r"[ \t\r\f\v]+", " ", txt)
    lines = [line.strip() for line in txt.split("\n") if line.strip()]
    return "\n".join(lines).strip()


def extract_filters_from_html(page_html: str):
    waste_types_by_name = {w["name"]: dict(w) for w in DEFAULT_WASTE_TYPES}
    waste_types_by_id = {w["id"]: dict(w) for w in DEFAULT_WASTE_TYPES}

    select_waste = re.search(
        r'<select[^>]*name="communal_waste"[^>]*>(.*?)</select>',
        page_html,
        re.DOTALL | re.IGNORECASE,
    )
    if select_waste:
        for opt_match in re.finditer(
            r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>',
            select_waste.group(1),
            re.DOTALL | re.IGNORECASE,
        ):
            opt_id = opt_match.group(1).strip()
            opt_name = clean_text(opt_match.group(2))
            if opt_id == "0" or not opt_name:
                continue
            if opt_id not in waste_types_by_id and opt_name not in waste_types_by_name:
                new_entry = {
                    "id": opt_id,
                    "name": opt_name,
                    "shortName": opt_name,
                    "color": "#00aeef",
                    "category": f"type_{opt_id}",
                    "defaultNotify": "sběrného dvora" not in opt_name.lower(),
                    "isCollection": "sběrného dvora" not in opt_name.lower(),
                }
                waste_types_by_id[opt_id] = new_entry
                waste_types_by_name[opt_name] = new_entry

    places_by_id = {p["id"]: dict(p) for p in DEFAULT_PLACES}
    select_place = re.search(
        r'<select[^>]*name="communal_place"[^>]*>(.*?)</select>',
        page_html,
        re.DOTALL | re.IGNORECASE,
    )
    if select_place:
        for opt_match in re.finditer(
            r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>',
            select_place.group(1),
            re.DOTALL | re.IGNORECASE,
        ):
            opt_id = opt_match.group(1).strip()
            opt_name = clean_text(opt_match.group(2))
            if opt_id == "0" or not opt_name:
                continue
            if opt_id not in places_by_id:
                places_by_id[opt_id] = {"id": opt_id, "name": opt_name}

    return list(waste_types_by_name.values()), list(places_by_id.values())


def parse_month_events(page_html: str, waste_lookup: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []

    # Najít všechny buňky s událostmi (obsahující data-tip="tooltipYYYYMMDD")
    for match in re.finditer(
        r'data-tip="tooltip(\d{8})"[^>]*>\s*<div class="gcm-calendar-event">(.*?)<div class="sr-only"\s+id="tooltip\1">(.*?)</div>\s*</div>\s*</a>',
        page_html,
        re.DOTALL | re.IGNORECASE,
    ):
        raw_date = match.group(1)
        event_block = match.group(2)
        tooltip_block = match.group(3)

        date_iso = f"{raw_date[0:4]}-{raw_date[4:6]}-{raw_date[6:8]}"

        # Získat páry gcm-calendar-desc a gcm-calendar-venue
        item_pattern = re.compile(
            r'<div class="gcm-calendar-desc">(.*?)</div>\s*<div class="gcm-calendar-venue">(.*?)</div>',
            re.DOTALL | re.IGNORECASE,
        )

        # Získat případné poznámky z tooltipu (např. <p><b>...</b></p>)
        tooltip_notes: Dict[str, str] = {}
        for tip_item in re.finditer(
            r"<p><b>(.*?)</b></p>.*?<b>(.*?)</b>",
            tooltip_block,
            re.DOTALL | re.IGNORECASE,
        ):
            note_txt = clean_text(tip_item.group(1))
            w_name = clean_text(tip_item.group(2))
            if w_name and note_txt:
                tooltip_notes[w_name] = note_txt

        for item_match in item_pattern.finditer(event_block):
            desc_html = item_match.group(1)
            venue_html = item_match.group(2)

            color_match = re.search(r"background-color:\s*([^;\"']+)", desc_html, re.IGNORECASE)
            raw_color = normalize_color(color_match.group(1)) if color_match else "#00aeef"

            name_match = re.search(
                r'<span class="gcm-communal-name">(.*?)</span>',
                desc_html,
                re.DOTALL | re.IGNORECASE,
            )
            waste_name = clean_text(name_match.group(1)) if name_match else "Komunální událost"

            desc_match = re.search(
                r'<span class="gcm-communal-waste-desc">(.*?)</span>',
                desc_html,
                re.DOTALL | re.IGNORECASE,
            )
            waste_desc = clean_text(desc_match.group(1)) if desc_match else waste_name

            venues = [
                clean_text(v)
                for v in re.findall(
                    r'<span class="gcm-calendar-venue-fullname">(.*?)</span>',
                    venue_html,
                    re.DOTALL | re.IGNORECASE,
                )
                if clean_text(v)
            ]

            w_meta = waste_lookup.get(waste_name)
            if w_meta:
                waste_id = w_meta["id"]
                short_name = w_meta["shortName"]
                is_collection = w_meta["isCollection"]
                # Pokud je barva černá pro sběrný dvůr, použijeme čitelnou barvu z meta
                color = w_meta["color"] if raw_color in ("#000000", "#000") else raw_color
                w_meta["color"] = color
            else:
                waste_id = "0"
                short_name = waste_name
                is_collection = "sběrného dvora" not in waste_name.lower()
                color = raw_color

            note = tooltip_notes.get(waste_name, "")

            # Unikátní klíč pro deduplikaci (datum + název typu odpadu)
            dedup_key = f"{date_iso}|{waste_name}"
            event_id = hashlib.md5(dedup_key.encode("utf-8")).hexdigest()[:12]

            events.append(
                {
                    "id": event_id,
                    "date": date_iso,
                    "wasteTypeId": waste_id,
                    "wasteTypeName": waste_name,
                    "shortName": short_name,
                    "description": waste_desc,
                    "note": note,
                    "places": venues if venues else ["Loštice"],
                    "color": color,
                    "isCollection": is_collection,
                }
            )

    return events


def export_ics(events: List[Dict[str, Any]], filepath: str, updated_at_iso: str):
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Svoz odpadu Loštice//CZ",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Svoz odpadu Loštice",
        "X-WR-TIMEZONE:Europe/Prague",
    ]
    try:
        dt_updated = datetime.datetime.fromisoformat(updated_at_iso.replace("Z", "+00:00"))
        now_stamp = dt_updated.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    except Exception:
        now_stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for ev in events:
        if not ev.get("isCollection", True):
            continue
        dt_str = ev["date"].replace("-", "")
        dt_date = datetime.date.fromisoformat(ev["date"])
        next_day_str = (dt_date + datetime.timedelta(days=1)).strftime("%Y%m%d")
        places_str = ", ".join(ev.get("places", []))
        desc = ev.get("description", "").replace("\n", "\\n")
        if ev.get("note"):
            desc += "\\n" + ev["note"].replace("\n", "\\n")
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{ev['id']}@svoz-lostice.cz",
                f"DTSTAMP:{now_stamp}",
                f"DTSTART;VALUE=DATE:{dt_str}",
                f"DTEND;VALUE=DATE:{next_day_str}",
                f"SUMMARY:{ev['shortName']} ({places_str})",
                f"DESCRIPTION:{desc}",
                f"LOCATION:{places_str}",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    with open(filepath, "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\r\n".join(lines) + "\r\n")


def fill_missing_2027_months_from_pdf(
    all_events_by_key: Dict[str, Dict[str, Any]]
) -> int:
    """Doplní měsíce roku 2027 bez živých dat z oficiálního PDF harmonogramu města Loštice."""
    months_with_live_data = {
        ev["date"][:7]
        for ev in all_events_by_key.values()
        if ev["date"].startswith("2027-")
    }
    added = 0
    for template in OFFICIAL_2027_PDF_EVENTS:
        for date_iso in template["dates"]:
            if date_iso[:7] in months_with_live_data:
                continue
            dedup_key = f"{date_iso}|{template['wasteTypeName']}"
            if dedup_key in all_events_by_key:
                continue
            event_id = hashlib.md5(dedup_key.encode("utf-8")).hexdigest()[:12]
            all_events_by_key[dedup_key] = {
                "id": event_id,
                "date": date_iso,
                "wasteTypeId": template["wasteTypeId"],
                "wasteTypeName": template["wasteTypeName"],
                "shortName": template["shortName"],
                "description": template["description"],
                "note": "",
                "places": list(template["places"]),
                "color": template["color"],
                "isCollection": template["isCollection"],
            }
            added += 1
    return added


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    today = datetime.date.today()
    years_to_scrape = sorted({today.year, today.year + 1})

    print(f"[*] Stahuji hlavní stránku {BASE_URL} ...")
    initial_html = fetch_html(BASE_URL)
    waste_types, places = extract_filters_from_html(initial_html)
    waste_lookup = {w["name"]: w for w in waste_types}

    all_events_by_key: Dict[str, Dict[str, Any]] = {}

    for year in years_to_scrape:
        for month in range(1, 13):
            url = f"{BASE_URL}?communal_month={month}&communal_year={year}"
            print(f"    -> Stahuji {month:02d}/{year} ...")
            try:
                page_html = fetch_html(url)
                month_events = parse_month_events(page_html, waste_lookup)
                for ev in month_events:
                    key = f"{ev['date']}|{ev['wasteTypeName']}"
                    if key not in all_events_by_key:
                        all_events_by_key[key] = ev
                    else:
                        # Sloučit případná další místa
                        existing_places = all_events_by_key[key]["places"]
                        for p in ev["places"]:
                            if p not in existing_places:
                                existing_places.append(p)
            except Exception as e:
                print(f"    [!] Chyba při stahování {month:02d}/{year}: {e}")

    if 2027 in years_to_scrape:
        added_2027 = fill_missing_2027_months_from_pdf(all_events_by_key)
        if added_2027:
            print(f"[*] Doplněno {added_2027} událostí pro rok 2027 z oficiálního PDF harmonogramu.")

    sorted_events = sorted(
        all_events_by_key.values(),
        key=lambda x: (x["date"], not x["isCollection"], x["shortName"]),
    )

    json_path = os.path.join(DATA_DIR, "calendar.json")
    updated_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
            if (
                existing.get("wasteTypes") == waste_types
                and existing.get("places") == places
                and existing.get("events") == sorted_events
                and existing.get("updatedAt")
            ):
                updated_at = existing["updatedAt"]
                print("[*] Data jsou beze změny, ponechávám původní updatedAt.")
        except Exception:
            pass

    payload = {
        "municipality": "Město Loštice",
        "sourceUrl": BASE_URL,
        "updatedAt": updated_at,
        "wasteTypes": waste_types,
        "places": places,
        "events": sorted_events,
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    csv_path = os.path.join(DATA_DIR, "calendar.csv")
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Datum", "Zkratka", "Typ události", "Místo", "Popis", "Svoz odpadu"])
        for ev in sorted_events:
            writer.writerow(
                [
                    ev["date"],
                    ev["shortName"],
                    ev["wasteTypeName"],
                    ", ".join(ev["places"]),
                    ev["description"].replace("\n", " "),
                    "ANO" if ev["isCollection"] else "NE",
                ]
            )

    ics_path = os.path.join(DATA_DIR, "calendar.ics")
    export_ics(sorted_events, ics_path, updated_at)

    print(f"[+] Hotovo! Uloženo {len(sorted_events)} událostí do {json_path}")


if __name__ == "__main__":
    main()
