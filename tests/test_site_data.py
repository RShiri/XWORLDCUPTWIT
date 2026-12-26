#!/usr/bin/env python3
"""Checks on what the World Cup site publishes. Standard library only, no browser, about a second.

    python tests/test_site_data.py

bracket-parity asks "is the bracket right" and check_2026_identity asks "did a builder change
an output". This asks "do the published files agree with each other and with the results":
group tables against the matches, CSV and SQLite against data.js, every match with its page,
links that exist, and model claims in the text against the trained model's own numbers.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASH = os.path.join(ROOT, "wc2026_dashboard")
fails: list[str] = []
passed = 0


def check(ok: bool, msg: str) -> None:
    global passed
    if ok:
        passed += 1
    else:
        fails.append(msg)


def read(*parts: str) -> str:
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


def payload(path: str) -> dict:
    """The object in a `window.X = {...};` file."""
    text = read(path)
    return json.loads(text[text.index("{"): text.rindex("}") + 1])


EDITIONS = {2026: (DASH, 104, 48), 2022: (os.path.join(DASH, "editions", "2022"), 64, 32),
            2018: (os.path.join(DASH, "editions", "2018"), 64, 32)}
STATS = ("P", "W", "D", "L", "GF", "GA", "GD", "Pts")
COLUMN = dict(zip(STATS, ("played", "won", "drawn", "lost", "gf", "ga", "gd", "points")))   # in the CSV and SQLite files


def check_edition(year: int, base: str, n_matches: int, n_teams: int) -> None:
    d = payload(os.path.join(base, "data.js"))
    ms = d["matches"]
    check(len(ms) == n_matches, f"{year}: {len(ms)} matches, expected {n_matches}")
    check(len({m["id"] for m in ms}) == len(ms), f"{year}: a match id appears twice")
    check(all(re.fullmatch(r"\d{4}-\d\d-\d\d", m["date"] or "") for m in ms), f"{year}: a match without a date")
    rows = {r["team"]: r for g in d["standings"].values() for r in g}
    check(len(rows) == n_teams, f"{year}: {len(rows)} teams in the tables, expected {n_teams}")

    # The first meeting of two teams of one group is their group game; recount the tables from it.
    want = {t: dict.fromkeys(STATS, 0) for t in rows}
    seen = set()
    for m in sorted(ms, key=lambda m: m["date"]):
        h, a = m["home"], m["away"]
        pair = frozenset((h, a))
        if d["teamGroup"].get(h) is None or d["teamGroup"].get(h) != d["teamGroup"].get(a) or pair in seen:
            continue
        seen.add(pair)
        for t, f, g in ((h, m["hs"], m["as"]), (a, m["as"], m["hs"])):
            w = want[t]
            w["P"] += 1; w["GF"] += f; w["GA"] += g; w["GD"] += f - g
            w["W"] += f > g; w["D"] += f == g; w["L"] += f < g; w["Pts"] += 3 * (f > g) + (f == g)
    for t, r in rows.items():
        check(r["P"] == 3, f"{year}: {t} has {r['P']} group games in the table, expected 3")
        got = {k: r[k] for k in STATS}
        check(got == want[t], f"{year}: {t} table {got} does not match the results {want[t]}")

    # The downloads say the same as the page.
    with open(os.path.join(base, "database", "standings.csv"), encoding="utf-8-sig", newline="") as fh:
        table = {r["team"]: r for r in csv.DictReader(fh)}
    check(set(table) == set(rows), f"{year}: standings.csv has other teams than data.js")
    for t, r in rows.items():
        check(all(int(table[t][COLUMN[k]]) == r[k] for k in STATS), f"{year}: standings.csv differs for {t}")
    db = next(f for f in os.listdir(os.path.join(base, "database")) if f.endswith(".sqlite"))
    con = sqlite3.connect(os.path.join(base, "database", db))
    try:
        got = dict(con.execute("SELECT team, points FROM standings"))
        n = con.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
    finally:
        con.close()
    check(got == {t: r["Pts"] for t, r in rows.items()}, f"{year}: points in the SQLite file differ from data.js")
    check(n == n_matches, f"{year}: {n} matches in the SQLite file")

    # Every match opens, and every picture it links to is in the repository.
    for m in ms:
        if m["has_events"]:
            check(os.path.isfile(os.path.join(base, "matches_detail", m["id"] + ".js")), f"{year}: no detail file for {m['id']}")
        for k in ("png", "png_dark"):
            if m.get(k):
                check(os.path.isfile(os.path.normpath(os.path.join(DASH, m[k]))), f"{year}: missing picture {m[k]}")


def check_breaks() -> None:
    b = payload(os.path.join(DASH, "breaks.js"))
    check(all(m["d"] for m in b["matches"]), "breaks.js: a match without a date")
    ids = {m["id"] for m in payload(os.path.join(DASH, "data.js"))["matches"]}
    check({m["id"] for m in b["matches"]} <= ids, "breaks.js: a match that data.js does not have")


def check_pages() -> None:
    for name in ("index.html", "match.html"):
        html = read(DASH, name)
        for ref in re.findall(r'(?:src|href)="([^"#?:]+\.(?:css|js|png|svg|html|csv|sqlite))"', html):
            check(os.path.isfile(os.path.normpath(os.path.join(DASH, ref))), f"{name}: missing file {ref}")
        for tag in ("description", "og:title", "og:image"):
            check(f'="{tag}"' in html, f"{name}: no {tag}")
    html = read(DASH, "index.html")
    tabs, views = set(re.findall(r'data-view="(\w+)"', html)), set(re.findall(r'id="view-(\w+)"', html))
    check(tabs == views, f"tabs without a section, or the reverse: {tabs ^ views}")


def check_claims() -> None:
    """Training sizes in the text come from the model in use (xg_core_v3)."""
    text = read(DASH, "index.html") + read(DASH, "portfolio-content.js") + read(ROOT, "README.md")
    shots = json.loads(read(ROOT, "xg_core_v3", "xg_artifact.json"))["metrics"]["n_shots"]
    passes = json.loads(read(ROOT, "xg_core_v3", "xa_artifact.json"))["metrics"]["n_passes"]
    said = {int(x.replace(",", "")) for x in re.findall(r"(\d{2,3},\d{3})(?=\s*(?:real )?(?:shots|בעיטות))", text)}
    check(bool(said) and all(abs(x - shots) <= 500 for x in said), f"shots in the text {said}, in the model {shots}")
    said_p = {float(x) for x in re.findall(r"(\d\.\d) million (?:real )?passes", text)}
    check(bool(said_p) and all(abs(x * 1e6 - passes) < 5e4 for x in said_p), f"passes in the text {said_p}, in the model {passes}")


def main() -> int:
    for year, (base, n, t) in EDITIONS.items():
        check_edition(year, base, n, t)
    check_breaks()
    check_pages()
    check_claims()
    for f in fails:
        print("FAIL ", f)
    print(f"{passed} checks passed, {len(fails)} failed.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
