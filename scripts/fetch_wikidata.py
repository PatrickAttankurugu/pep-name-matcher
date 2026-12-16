"""Fetch name variants for African office holders from Wikidata.

For each of the 54 AU member states, selects people who are citizens (P27) of
the country and hold or held any position (P39), the same catchment AfricaPEP's
citizenship branch uses. For each person it collects the label and every alias
(skos:altLabel) in a fixed set of Latin-script languages.

Output: data/raw/entities.jsonl, one line per person:
  {"qid": "Q...", "country": "GH", "names": [{"name": ..., "lang": ..., "kind": "label"|"alias"}]}

Wikidata content is CC0. The script is polite: two small queries per country,
a 4 second pause between queries, retries with backoff on errors, and a
per-country cache in data/raw/by_country/ so a rerun resumes.

Run: python scripts/fetch_wikidata.py
"""
from __future__ import annotations

import csv
import io
import json
import sys
import time
from pathlib import Path

import requests

ENDPOINT = "https://query.wikidata.org/sparql"
USER_AGENT = "pep-name-matcher-dataset-builder/0.1 (research; python-requests)"
LANGS = ["en", "fr", "pt", "es", "de", "it", "nl", "sw", "ha", "yo", "ig", "wo", "so", "af", "mul"]
PAUSE_SECONDS = 4.0

# Same map as AfricaPEP africapep/scraper/spiders/wikidata_scraper.py
COUNTRY_QIDS = {
    "DZ": "Q262", "AO": "Q916", "BJ": "Q962", "BW": "Q963",
    "BF": "Q965", "BI": "Q967", "CM": "Q1009", "CV": "Q1011",
    "CF": "Q929", "TD": "Q657", "KM": "Q970", "CG": "Q971",
    "CD": "Q974", "CI": "Q1008", "DJ": "Q977", "EG": "Q79",
    "GQ": "Q983", "ER": "Q986", "SZ": "Q1050", "ET": "Q115",
    "GA": "Q1000", "GM": "Q1005", "GH": "Q117", "GN": "Q1006",
    "GW": "Q1007", "KE": "Q114", "LS": "Q1013", "LR": "Q1014",
    "LY": "Q1016", "MG": "Q1019", "MW": "Q1020", "ML": "Q912",
    "MR": "Q1025", "MU": "Q1027", "MA": "Q1028", "MZ": "Q1029",
    "NA": "Q1030", "NE": "Q1032", "NG": "Q1033", "RW": "Q1037",
    "ST": "Q1039", "SN": "Q1041", "SC": "Q1042", "SL": "Q1044",
    "SO": "Q1045", "ZA": "Q258", "SS": "Q958", "SD": "Q1049",
    "TZ": "Q924", "TG": "Q945", "TN": "Q948", "UG": "Q1036",
    "ZM": "Q953", "ZW": "Q954",
}

# One query per (country, name kind). Splitting labels from aliases keeps each
# query well inside the endpoint's 60 second limit.
QUERY = """
SELECT ?person ?name WHERE {{
  ?person wdt:P27 wd:{country_qid} .
  FILTER EXISTS {{ ?person wdt:P39 [] }}
  ?person {predicate} ?name .
  FILTER(LANG(?name) IN ({langs}))
}}
"""
PREDICATES = {"label": "rdfs:label", "alias": "skos:altLabel"}


def run_query(country_qid: str, kind: str, retries: int = 5) -> list[dict]:
    langs = ",".join(f'"{lang}"' for lang in LANGS)
    query = QUERY.format(country_qid=country_qid, predicate=PREDICATES[kind], langs=langs)
    delay = 15.0
    for attempt in range(retries):
        try:
            resp = requests.get(
                ENDPOINT,
                params={"query": query},
                headers={"Accept": "text/csv", "User-Agent": USER_AGENT},
                timeout=90,
            )
            if resp.status_code == 200:
                resp.encoding = "utf-8"
                rows = list(csv.DictReader(io.StringIO(resp.text)))
                for r in rows:
                    r["kind"] = kind
                return rows
            print(f"  HTTP {resp.status_code}, retry {attempt + 1} in {delay:.0f}s", file=sys.stderr)
        except requests.RequestException as exc:
            print(f"  {type(exc).__name__}, retry {attempt + 1} in {delay:.0f}s", file=sys.stderr)
        time.sleep(delay)
        delay *= 2
    raise RuntimeError(f"query failed for {country_qid} {kind}")


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "data" / "raw"
    out_dir.mkdir(parents=True, exist_ok=True)
    entities: dict[str, dict] = {}
    cache_dir = out_dir / "by_country"
    cache_dir.mkdir(exist_ok=True)
    for cc, qid in COUNTRY_QIDS.items():
        cache = cache_dir / f"{cc}.json"
        if cache.exists():
            rows = json.loads(cache.read_text(encoding="utf-8"))
        else:
            rows = []
            for kind in PREDICATES:
                rows += run_query(qid, kind)
                time.sleep(PAUSE_SECONDS)
            cache.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        before = len(entities)
        for row in rows:
            pqid = row["person"].rsplit("/", 1)[-1]
            ent = entities.setdefault(pqid, {"qid": pqid, "country": cc, "names": []})
            name = row["name"].strip()
            if name and not any(n["name"] == name for n in ent["names"]):
                ent["names"].append({"name": name, "kind": row["kind"]})
        print(f"{cc}: {len(rows)} rows, {len(entities) - before} new people", file=sys.stderr, flush=True)

    path = out_dir / "entities.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for ent in entities.values():
            f.write(json.dumps(ent, ensure_ascii=False) + "\n")
    print(f"wrote {len(entities)} people to {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
