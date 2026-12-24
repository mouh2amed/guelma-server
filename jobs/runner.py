"""Small scheduler. Reads jobs.json and runs the scripts in jobs/scripts/."""
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent


def due(job, last, now):
    """last: datetime of the previous run, or None."""
    if not job.get("enabled", True):
        return False
    if "every_minutes" in job:
        return last is None or (now - last).total_seconds() >= job["every_minutes"] * 60
    hour, minute = map(int, job["daily_at"].split(":"))
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return target <= now and (last is None and (now - target).total_seconds() < 120 or last is not None and last < target)


def run(job):
    script = (HERE / "scripts" / job["script"]).resolve()
    if script.parent != (HERE / "scripts").resolve():
        raise ValueError("scripts must live in jobs/scripts")
    subprocess.run([sys.executable, str(script)], timeout=job.get("timeout", 3600), check=True)


def main():
    last = {}
    print("Jobs ready")
    while True:
        try:
            jobs = json.loads((HERE / "jobs.json").read_text())
        except ValueError as err:
            print(f"jobs.json has a mistake: {err}")
            jobs = []
        for job in jobs:
            now, name = datetime.now(), job.get("name", "?")
            try:
                if due(job, last.get(name), now):
                    last[name] = now
                    print(f"{now:%Y-%m-%d %H:%M} start {name}")
                    run(job)
                    print(f"{datetime.now():%Y-%m-%d %H:%M} done  {name}")
            except Exception as err:
                print(f"{now:%Y-%m-%d %H:%M} FAILED {name}: {err}")
        time.sleep(30)


if __name__ == "__main__":
    main()
