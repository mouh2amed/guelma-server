"""Add one line to data/jobs/health.csv: time, temperature, free memory, load."""
import re
from datetime import datetime
from pathlib import Path

temps = []
for zone in Path("/sys/class/thermal").glob("thermal_zone*/temp"):
    try:
        value = int(zone.read_text())
        temps.append(value / 1000 if value > 1000 else value)
    except (OSError, ValueError):
        pass
free = int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text()).group(1)) // 1024
load = Path("/proc/loadavg").read_text().split()[0]
out = Path("/data/health.csv")
new = not out.exists()
with out.open("a") as f:
    if new:
        f.write("time,temp_c,free_mb,load\n")
    f.write(f"{datetime.now():%Y-%m-%d %H:%M},{max(temps, default='')},{free},{load}\n")
