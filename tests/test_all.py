"""Run: python3 -m unittest discover tests   (no internet or Docker needed)"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "hub"), str(ROOT / "jobs")]
import app  # noqa: E402
import runner  # noqa: E402
import sports  # noqa: E402

YEAR = datetime.now(timezone.utc).year
SOON = datetime.now(timezone.utc) + timedelta(days=9)


def race(date):
    return {"raceName": "Test GP", "date": f"{date:%Y-%m-%d}", "time": "13:00:00Z", "Sprint": {},
            "Circuit": {"circuitName": "Test Ring", "Location": {"country": "Testland"}}}


def fake(url):
    """Same shapes as the real services, with invented values."""
    old = datetime(2020, 5, 1, tzinfo=timezone.utc)
    if "/f1/" in url:
        driver = {"givenName": "Ana", "familyName": "Test"}
        team = {"name": "Team T"}
        if "driverStandings" in url:
            lst = {"DriverStandings": [{"position": "1", "points": "10", "Driver": driver, "Constructors": [team]}]}
            return {"MRData": {"StandingsTable": {"StandingsLists": [lst]}}}
        if "constructorStandings" in url:
            lst = {"ConstructorStandings": [{"position": "1", "points": "20", "Constructor": team}]}
            return {"MRData": {"StandingsTable": {"StandingsLists": [lst]}}}
        if "results" in url:
            res = [{"positionText": "1", "Driver": driver, "Constructor": team, "Time": {"time": "1:30:00.000"}},
                   {"positionText": "R", "Driver": driver, "Constructor": team, "status": "Retired"}]
            return {"MRData": {"RaceTable": {"Races": [{"raceName": "Test GP", "Results": res}]}}}
        return {"MRData": {"RaceTable": {"Races": [race(SOON if f"/{YEAR + 1}." in url else old)]}}}
    if "world-standings" in url:
        r = {"position": 1, "rider": {"full_name": "Bo Test"}, "team_name": "Moto T", "points": 412.5}
        return {"classification": {"rider": [r], "team": None}}
    if "/v1/events" in url:
        return [{"name": "Moto GP", "kind": "GP", "country": "TT", "circuit": {"name": "Ring"},
                 "date_start": SOON.isoformat(), "date_end": (SOON + timedelta(days=2)).isoformat()}]
    if "scoreboard" in url:
        c = [{"homeAway": h, "score": "99", "team": {"displayName": n}} for h, n in (("home", "Homes"), ("away", "Aways"))]
        return {"events": [{"date": "2026-01-23T00:00Z", "competitions": [
            {"competitors": c, "status": {"type": {"state": "in", "shortDetail": "Q3 4:10"}}}]}]}
    st = lambda w, s: [{"name": "wins", "displayValue": w}, {"name": "losses", "displayValue": "5"},
                       {"name": "gamesBehind", "displayValue": "-"}, {"name": "playoffSeed", "value": s}]
    return {"children": [{"name": "East", "standings": {"entries": [
        {"team": {"displayName": "Second"}, "stats": st("8", 2.0)}, {"team": {"displayName": "First"}, "stats": st("9", 1.0)}]}}]}


class Sports(unittest.TestCase):
    def setUp(self):
        self.real, sports.fetch = sports.fetch, fake
        sports._cache.clear()

    def tearDown(self):
        sports.fetch = self.real

    def test_every_source_parses(self):
        for name in sports.SOURCES:
            self.assertTrue(sports.get(name)["ok"], name)

    def test_finished_season_moves_to_next_year(self):
        self.assertFalse(sports.f1_calendar()[0]["done"])

    def test_nba_table_is_sorted(self):
        self.assertEqual([r["name"] for r in sports.nba_table()[0]["rows"]], ["First", "Second"])

    def test_failure_keeps_last_answer(self):
        good = sports.get("f1-drivers")
        sports._cache["f1-drivers"]["until"] = 0
        sports.fetch = lambda url: 1 / 0
        old = sports.get("f1-drivers")
        self.assertTrue(old["stale"] and old["data"] == good["data"])
        self.assertFalse(sports.get("nba-games")["ok"])


class Web(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        site = cls.tmp / "sites" / "demo"
        site.mkdir(parents=True)
        (site / "index.html").write_text("<title>Demo app</title>hello")
        (site / ".secret").write_text("x")
        (cls.tmp / "outside.txt").write_text("private")
        os.symlink(cls.tmp / "outside.txt", site / "leak.txt")
        app.SITES = cls.tmp / "sites"
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(app.Handler, directory=str(app.SITES)))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        shutil.rmtree(cls.tmp)

    def code(self, path):
        try:
            return urllib.request.urlopen(self.url + path).status
        except urllib.error.HTTPError as e:
            e.close()
            return e.code

    def test_pages(self):
        for p in list(app.PAGES) + ["/api/status", "/api/apps", "/apps/demo/", "/apps/demo"]:
            self.assertEqual(self.code(p), 200, p)

    def test_blocked(self):
        for p in ("/apps/", "/apps/demo/.secret", "/apps/demo/leak.txt", "/apps/../app.py", "/apps/%2e%2e/outside.txt",
                  "/apps/..%2f..%2foutside.txt", "/api/sports/nope", "/nothing"):
            self.assertEqual(self.code(p), 404, p)

    def test_app_is_listed(self):
        with urllib.request.urlopen(self.url + "/api/apps") as r:
            self.assertEqual(json.load(r)["sites"], [{"id": "demo", "title": "Demo app"}])


class Jobs(unittest.TestCase):
    def test_due(self):
        now = datetime(2026, 1, 2, 8, 0, 30)
        every, daily = {"every_minutes": 30}, {"daily_at": "08:00"}
        self.assertTrue(runner.due(every, None, now))
        self.assertFalse(runner.due(every, now - timedelta(minutes=5), now))
        self.assertTrue(runner.due(daily, None, now))
        self.assertFalse(runner.due(daily, None, now.replace(hour=12)))
        self.assertTrue(runner.due(daily, now - timedelta(days=1), now))
        self.assertFalse(runner.due(daily, now, now + timedelta(minutes=1)))
        self.assertFalse(runner.due({**every, "enabled": False}, None, now))


class Script(unittest.TestCase):
    """Runs ./server against stand-ins for docker, tailscale and sudo."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.repo = self.d / "my server"
        shutil.copytree(ROOT, self.repo, ignore=shutil.ignore_patterns(".git", "data", "backups", ".env"))
        fakes = self.d / "bin"
        fakes.mkdir()
        self.log = self.d / "log"
        make = {"docker": 'echo "docker $*" >> "$LOG"; case "$*" in *"--status running"*) echo hub; echo jellyfin;; esac',
                "tailscale": 'echo "tailscale $*" >> "$LOG"; case "$*" in *json*) echo \'{"Self":{"DNSName":"pi.tail.ts.net."}}\';; esac',
                "sudo": 'exec "$@"', "curl": "exit 0"}
        for n, body in make.items():
            f = fakes / n
            f.write_text(f"#!/bin/bash\n{body}\n")
            f.chmod(0o755)
        self.env = {**os.environ, "PATH": f"{fakes}:{os.environ['PATH']}", "LOG": str(self.log)}
        text = (self.repo / ".env.example").read_text()
        (self.repo / ".env").write_text(text.replace("=1000", f"={os.getuid()}"))

    def tearDown(self):
        shutil.rmtree(self.d)

    def run_it(self, *args, ok=True, **kw):
        r = subprocess.run([str(self.repo / "server"), *args], env=self.env, capture_output=True, text=True, **kw)
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        return r

    def profiles(self):
        return [x for x in (self.repo / ".env").read_text().splitlines() if x.startswith("COMPOSE_PROFILES=")][0][17:]

    def test_add_and_remove(self):
        self.run_it("add", "lab")
        self.run_it("add", "lab")
        self.assertEqual(self.profiles(), "films,lab")
        self.assertIn("--https=8444 http://127.0.0.1:3000", self.log.read_text())
        self.run_it("remove", "films")
        self.run_it("remove", "lab")
        self.assertEqual(self.profiles(), "")
        self.assertNotEqual(self.run_it("add", "nonsense", ok=False).returncode, 0)

    def test_backup_then_restore(self):
        saved = self.repo / "data" / "monitor" / "x.txt"
        saved.parent.mkdir(parents=True)
        saved.write_text("before")
        self.run_it("backup")
        calls = self.log.read_text()
        self.assertLess(calls.index("compose stop hub jellyfin"), calls.index("compose start hub jellyfin"))
        file = next((self.repo / "backups").glob("*.tar.gz"))
        self.assertEqual(file.stat().st_mode & 0o777, 0o600)
        saved.write_text("after")
        self.run_it("restore", f"backups/{file.name}", input="yes\n")
        self.assertEqual(saved.read_text(), "before")

    def test_failed_backup_restarts_apps(self):
        (self.d / "bin" / "tar").write_text("#!/bin/bash\nexit 1\n")
        (self.d / "bin" / "tar").chmod(0o755)
        self.assertNotEqual(self.run_it("backup", ok=False).returncode, 0)
        self.assertIn("compose start hub jellyfin", self.log.read_text())


class Compose(unittest.TestCase):
    def test_no_port_is_public(self):
        import re
        ports = re.findall(r'"([\d.:]+:\d+(?:/tcp)?)"', (ROOT / "compose.yaml").read_text())
        self.assertGreater(len(ports), 5)
        self.assertTrue(all(p.startswith("127.0.0.1:") for p in ports), ports)


if __name__ == "__main__":
    unittest.main()
