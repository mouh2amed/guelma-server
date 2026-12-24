"""Sports data for Courtside. Free public sources, no API key.

F1 uses Jolpica (the Ergast successor). NBA uses ESPN's site API and MotoGP uses
the API behind motogp.com: both are unofficial and can change without warning,
so each source is parsed on its own and a failure never hides the others.
"""
import json
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone

F1 = "https://api.jolpi.ca/ergast/f1"
ESPN = "https://site.api.espn.com/apis"
MOTO = "https://api.pulselive.motogp.com/motogp"
MOTOGP_CLASS = "e8c110ad-64aa-4e8e-8a86-f2f152f6a942"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "courtside-personal/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.load(r)


def now():
    return datetime.now(timezone.utc)


def parse_time(text):
    """ISO text to an aware datetime. A date alone counts until the end of that day."""
    if not text:
        return None
    if len(text) == 10:
        return datetime.fromisoformat(text).replace(tzinfo=timezone.utc) + timedelta(hours=23, minutes=59)
    d = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def calendar(load, year):
    """Events of this season, or of the next one once this season is over."""
    events, today = load(year), now()
    if not any(parse_time(e["end"]) and parse_time(e["end"]) >= today for e in events):
        try:
            events = load(year + 1) or events
        except Exception:
            pass  # next season is not published yet
    for e in events:
        end = parse_time(e["end"])
        e["done"] = bool(end and end < today)
    return events


def f1_calendar():
    def load(year):
        races = fetch(f"{F1}/{year}.json")["MRData"]["RaceTable"]["Races"]
        out = []
        for r in races:
            start = f"{r['date']}T{r['time']}" if r.get("time") else r["date"]
            end = (parse_time(start) + timedelta(hours=3)).isoformat() if r.get("time") else r["date"]
            c = r["Circuit"]
            out.append({"name": r["raceName"], "place": f"{c['circuitName']}, {c['Location']['country']}",
                        "start": start, "end": end, "sprint": "Sprint" in r})
        return out
    return calendar(load, now().year)


def f1_drivers():
    lists = fetch(f"{F1}/current/driverStandings.json")["MRData"]["StandingsTable"]["StandingsLists"]
    rows = lists[0]["DriverStandings"] if lists else []
    return [{"pos": r.get("position") or r.get("positionText", "-"),
             "name": f"{r['Driver']['givenName']} {r['Driver']['familyName']}",
             "team": r["Constructors"][-1]["name"] if r.get("Constructors") else "",
             "points": r["points"]} for r in rows]


def f1_teams():
    lists = fetch(f"{F1}/current/constructorStandings.json")["MRData"]["StandingsTable"]["StandingsLists"]
    rows = lists[0]["ConstructorStandings"] if lists else []
    return [{"pos": r.get("position") or r.get("positionText", "-"), "name": r["Constructor"]["name"],
             "team": "", "points": r["points"]} for r in rows]


def f1_last():
    races = fetch(f"{F1}/current/last/results.json")["MRData"]["RaceTable"]["Races"]
    if not races:
        return {"race": "", "rows": []}
    r = races[0]
    return {"race": r["raceName"], "rows": [
        {"pos": x["positionText"], "name": f"{x['Driver']['givenName']} {x['Driver']['familyName']}",
         "team": x["Constructor"]["name"], "points": (x.get("Time") or {}).get("time") or x.get("status", "")}
        for x in r["Results"][:10]]}


def motogp_calendar():
    def load(year):
        out = []
        for e in fetch(f"{MOTO}/v1/events?seasonYear={year}&kind=GP"):
            if e.get("kind") not in (None, "GP"):
                continue
            place = ", ".join(x for x in [(e.get("circuit") or {}).get("name"), e.get("country")] if x)
            out.append({"name": e["name"], "place": place, "start": e.get("date_start"),
                        "end": e.get("date_end") or e.get("date_start"), "sprint": False})
        return sorted(out, key=lambda e: e["start"] or "")
    return calendar(load, now().year)


def motogp_riders():
    data = fetch(f"{MOTO}/v2/results/world-standings?category={MOTOGP_CLASS}&type=rider")
    return [{"pos": r["position"], "name": r["rider"]["full_name"], "team": r.get("team_name") or "",
             "points": r["points"]} for r in data["classification"]["rider"] or []]


def nba_games():
    out = []
    for e in fetch(f"{ESPN}/site/v2/sports/basketball/nba/scoreboard").get("events", []):
        comp = e["competitions"][0]
        side = {c["homeAway"]: c for c in comp["competitors"]}
        kind = (comp.get("status") or e["status"])["type"]
        out.append({"start": e["date"], "state": kind["state"],
                    "detail": kind.get("shortDetail") or kind.get("detail", ""),
                    **{k: {"name": side[k]["team"]["displayName"], "score": side[k].get("score", "")}
                       for k in ("home", "away")}})
    return out


def nba_table():
    out = []
    for conf in fetch(f"{ESPN}/v2/sports/basketball/nba/standings")["children"]:
        rows = []
        for t in conf["standings"]["entries"]:
            s = {x.get("name"): x for x in t["stats"]}
            show = lambda k: s[k].get("displayValue", "") if k in s else ""
            rows.append({"seed": (s.get("playoffSeed") or {}).get("value") or 99,
                         "name": t["team"]["displayName"], "wins": show("wins"),
                         "losses": show("losses"), "behind": show("gamesBehind")})
        rows.sort(key=lambda r: r["seed"])
        out.append({"name": conf["name"], "rows": rows})
    return out


# name: (loader, seconds to keep the answer)
SOURCES = {
    "f1-calendar": (f1_calendar, 6 * 3600), "f1-drivers": (f1_drivers, 1800),
    "f1-teams": (f1_teams, 1800), "f1-last": (f1_last, 1800),
    "motogp-calendar": (motogp_calendar, 6 * 3600), "motogp-riders": (motogp_riders, 1800),
    "nba-games": (nba_games, 45), "nba-table": (nba_table, 1800),
}
_cache, _locks = {}, {k: threading.Lock() for k in SOURCES}


def get(name):
    """Cached answer. If the source fails, the last good answer comes back marked stale."""
    load, ttl = SOURCES[name]
    with _locks[name]:
        hit = _cache.get(name)
        if hit and time.time() < hit["until"]:
            return hit["body"]
        try:
            body = {"ok": True, "stale": False, "updated": now().isoformat(), "data": load()}
            _cache[name] = {"until": time.time() + ttl, "body": body}
        except Exception as err:
            print(f"{name}: {type(err).__name__}: {err}")
            old = hit["body"] if hit else None
            if old and old["ok"]:
                body = {**old, "stale": True}
            else:
                body = {"ok": False, "stale": True, "updated": None, "data": None}
            _cache[name] = {"until": time.time() + 60, "body": body}
        return body


if __name__ == "__main__":
    bad = 0
    for key, (loader, _) in SOURCES.items():
        try:
            data = loader()
            size = len(data["rows"]) if isinstance(data, dict) else len(data)
            print(f"OK    {key:16} {size} entries" + ("" if size else "  (empty: normal off-season or on a day with no games)"))
        except Exception as error:
            bad += 1
            print(f"FAIL  {key:16} {type(error).__name__}: {error}")
    raise SystemExit(1 if bad else 0)
