path = "/data/data/com.termux/files/home/uni-stack/server.py"
with open(path, "r", encoding="utf-8") as f:
    src = f.read()

stats_block = """STATS_FILE = os.path.join(BASE_DIR, "usage_stats.json")
STATS_LOCK = threading.Lock()
USAGE_STATS = {"cpp": 0, "python": 0, "sql_oracle": 0, "network": 0, "ai": 0, "total_runs": 0}

def load_stats():
    global USAGE_STATS
    if os.path.exists(STATS_FILE):
        try:
            with open(STATS_FILE, "r", encoding="utf-8") as sf:
                data = json.load(sf)
                for k in USAGE_STATS:
                    if k in data:
                        USAGE_STATS[k] = int(data[k])
        except Exception:
            pass

def record_run(track):
    with STATS_LOCK:
        if track not in USAGE_STATS:
            USAGE_STATS[track] = 0
        USAGE_STATS[track] += 1
        USAGE_STATS["total_runs"] += 1
        try:
            with open(STATS_FILE, "w", encoding="utf-8") as sf:
                json.dump(USAGE_STATS, sf, indent=2)
        except Exception:
            pass
        summary = ", ".join(f"{k}={v}" for k, v in USAGE_STATS.items())
        print(f"[USAGE] {summary}", flush=True)

load_stats()
"""

if "USAGE_STATS" not in src:
    src = src.replace("SESSIONS_LOCK = threading.Lock()", "SESSIONS_LOCK = threading.Lock()\n\n" + stats_block, 1)

target_line = '            track = payload.get("track", "cpp")'
replacement_line = '            track = payload.get("track", "cpp")\n            record_run(track)'
if "record_run(track)" not in src and target_line in src:
    src = src.replace(target_line, replacement_line, 1)

with open(path, "w", encoding="utf-8") as f:
    f.write(src)

print("UPDATED server.py WITH USAGE STATS")
