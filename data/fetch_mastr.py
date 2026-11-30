"""Download a minimal extract of planned solar and battery units above 1 MW from MaStR.

Source: Marktstammdatenregister (Bundesnetzagentur), licence DL-DE-BY-2.0.
Operator names, addresses, coordinates and unit names are not stored.
"""
from datetime import date, datetime, timezone
from pathlib import Path
import re

import pandas as pd
import requests

URL = ("https://www.marktstammdatenregister.de/MaStR/Einheit/EinheitJson/"
       "GetErweiterteOeffentlicheEinheitStromerzeugung")
TECH = {"Solar": "2495", "Battery storage": "2496"}
PAGE_SIZE = 500
OUT = Path(__file__).parent / "mastr_planned_units_real.csv"


def to_date(value):
    match = re.search(r"-?\d+", value or "")
    return (datetime.fromtimestamp(int(match.group()) / 1000, timezone.utc).date().isoformat()
            if match else None)


def fetch(code):
    query = (f"Betriebs-Status~eq~'31'~and~Energieträger~eq~'{code}'"
             "~and~Bruttoleistung der Einheit~gt~'1000'")
    page, rows = 1, []
    while True:
        response = requests.get(URL, timeout=90, headers={"User-Agent": "Mozilla/5.0"}, params={
            "page": page, "pageSize": PAGE_SIZE, "sort": "", "group": "", "filter": query})
        response.raise_for_status()
        body = response.json()
        rows += body["Data"]
        if not body["Data"] or len(rows) >= body["Total"]:
            if len(rows) != body["Total"]:
                raise RuntimeError(f"Expected {body['Total']} rows, received {len(rows)}")
            return rows
        page += 1


def main():
    snapshot = date.today().isoformat()
    records = []
    for technology, code in TECH.items():
        rows = fetch(code)
        kept = [r for r in rows if technology == "Solar"
                or r.get("StromspeichertechnologieBezeichnung") == "Batterie"]
        print(technology, "downloaded:", len(rows), "kept:", len(kept))
        for r in kept:
            records.append({
                "mastr_id": r["MaStRNummer"], "technology": technology,
                "federal_state": r["Bundesland"] or "Not stated",
                "gross_capacity_mw": round(r["Bruttoleistung"] / 1000, 3),
                "registration_date": to_date(r["EinheitRegistrierungsdatum"]),
                "planned_commissioning_date": to_date(r["GeplantesInbetriebsnahmeDatum"]),
                "last_updated": to_date(r["DatumLetzteAktualisierung"]),
                "status": "Planned", "snapshot_date": snapshot, "data_label": "real"})
    df = pd.DataFrame(records).drop_duplicates("mastr_id")
    assert (df["gross_capacity_mw"] > 1).all()
    df.to_csv(OUT, index=False)
    print("Saved", len(df), "rows to", OUT.name)


if __name__ == "__main__":
    main()
