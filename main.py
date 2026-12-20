#!/usr/bin/env python3
"""DCC Roblox Username Scanner. Sequential, rate-limited, resumable."""
from itertools import product
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import csv
import json
import sqlite3
import time
import sys
import shutil
import fcntl
import argparse
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

from banner import show_banner

ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"
API = "https://auth.roblox.com/v1/usernames/validate"
OUT = Path("output")
WORDLIST_DIR = Path("wordlists")
DB_PATH = OUT / "roblox_scan.sqlite3"
CSV_PATH = OUT / "roblox_results.csv"
MIN_DELAY = 1.0
MAX_DELAY = 4.0
SLOW_RESPONSE_SECONDS = 3.0
WORD_EXTENSIONS = {".txt", ".dic", ".words"}
DEFAULT_WORDLIST_URL = "https://raw.githubusercontent.com/dwyl/english-words/master/words_alpha.txt"
DEFAULT_WORDLIST = WORDLIST_DIR / "english_words.txt"


def ask(prompt, default=""):
    value = input(prompt).strip()
    return value or default


def setup():
    OUT.mkdir(exist_ok=True)
    WORDLIST_DIR.mkdir(exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=30)
    db.execute("PRAGMA busy_timeout = 30000")
    db.execute("""CREATE TABLE IF NOT EXISTS checked (
        username TEXT PRIMARY KEY,
        status TEXT NOT NULL,
        code TEXT,
        message TEXT,
        checked_at TEXT NOT NULL
    )""")
    db.commit()
    if not CSV_PATH.exists():
        with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["number", "username", "available", "status", "api_code", "message", "checked_at"])
    return db


def ensure_default_wordlist():
    if DEFAULT_WORDLIST.exists() and DEFAULT_WORDLIST.stat().st_size > 100_000:
        return True
    WORDLIST_DIR.mkdir(parents=True, exist_ok=True)
    print("[i] Downloading starter dictionary on first launch...", flush=True)
    request = Request(DEFAULT_WORDLIST_URL, headers={"User-Agent": "DCC-Roblox-Username-Scanner/1.0"})
    try:
        with urlopen(request, timeout=30) as response:
            data = response.read(12_000_001)
        if len(data) > 12_000_000:
            print("[!] Dictionary is too large. Skipping word phase.")
            return False
        text = data.decode("utf-8", errors="ignore")
        unique = list(dict.fromkeys(line.strip().lower() for line in text.splitlines()
                                    if valid_local(line.strip().lower())))
        if not unique:
            print("[!] No usable words received.")
            return False
        DEFAULT_WORDLIST.write_text("\n".join(unique) + "\n", encoding="utf-8")
        print(f"[+] Loaded {len(unique):,} words automatically.")
        return True
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        print(f"[!] Dictionary download failed: {exc}")
        print("[i] Combination scan can still run.")
        return False


def discover_wordlists():
    return sorted(p for p in WORDLIST_DIR.rglob("*")
                  if p.is_file() and p.suffix.lower() in WORD_EXTENSIONS)


def valid_local(name):
    if not 3 <= len(name) <= 20:
        return False
    if not all(c in ALPHABET + "_" for c in name):
        return False
    if name.startswith("_") or name.endswith("_") or "__" in name:
        return False
    return True


def dictionary_candidates(files):
    for path in files:
        try:
            with path.open("r", encoding="utf-8", errors="ignore") as handle:
                for line in handle:
                    word = line.strip().lower()
                    if valid_local(word):
                        yield word
        except OSError as exc:
            print(f"[!] Cannot read {path}: {exc}")


def candidate_stream(include_four=True):
    # Short mixed names first, then four-character combinations, then real words.
    for length in ((3, 4) if include_four else (3,)):
        for chars in product(ALPHABET, repeat=length):
            yield "".join(chars), f"{length}-CHAR"
    for path in discover_wordlists():
        for word in dictionary_candidates([path]):
            yield word, f"WORD:{path.name}"


def api_check(username):
    params = urlencode({
        "request.username": username,
        "request.birthday": "2000-01-01",
        "request.context": "Signup",
    })
    request = Request(
        API + "?" + params,
        headers={
            "User-Agent": "DCC-Roblox-Username-Research/1.0",
            "Accept": "application/json",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8", errors="replace"))
            return classify_response(payload), str(payload.get("code", "")), str(payload.get("message", ""))
    except HTTPError as exc:
        if exc.code == 429:
            retry_after = exc.headers.get("Retry-After", "")
            return "RATE_LIMIT", "429", retry_after
        if exc.code in (403, 401):
            return "BLOCKED", str(exc.code), "Roblox rejected or challenged the request"
        return "ERROR", str(exc.code), str(exc.reason)
    except (URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return "ERROR", "NETWORK", str(exc)


def classify_response(payload):
    code = payload.get("code")
    message = str(payload.get("message", ""))
    # Roblox signup validation commonly returns code 0 for an available name,
    # code 1 when the name is already in use. Other codes mean invalid/rejected.
    if code == 0:
        return "AVAILABLE"
    if code == 1:
        return "TAKEN"
    return "INVALID"


def counts(db):
    rows = db.execute("SELECT status, COUNT(*) FROM checked GROUP BY status").fetchall()
    result = {k: 0 for k in ("AVAILABLE", "TAKEN", "INVALID", "ERROR")}
    result.update(dict(rows))
    return result


def render_dashboard(recent_by_phase, checked, started, current, active_phase, pace):
    """Render three compact phase tables side by side in one terminal screen."""
    elapsed = max(time.perf_counter() - started, 0.001)
    rate = checked / elapsed
    c = counts(DB)
    terminal_width = shutil.get_terminal_size((120, 30)).columns
    panel_width = max(20, (terminal_width - 2) // 3)
    inner_width = panel_width - 2
    name_width = max(3, inner_width - 14)
    phase_specs = (
        ("3-CHAR", "3-CHAR"),
        ("4-CHAR", "4-CHAR"),
        ("WORDLIST", "WORDLIST"),
    )
    panels = []
    for label, key in phase_specs:
        rows = recent_by_phase[key][-8:]
        lines = ["+" + "-" * inner_width + "+",
                 "|" + label.center(inner_width) + "|",
                 "|" + ("NO.   NAME" + " " * max(0, inner_width - 12) + "STATUS")[:inner_width].ljust(inner_width) + "|",
                 "+" + "-" * inner_width + "+"]
        for number, name, available, status in rows:
            short_status = {"AVAILABLE": "FOUND", "TAKEN": "TAKEN",
                            "INVALID": "INVALID", "ERROR": "ERROR"}.get(status, status[:7])
            content = f"{number:>5} {name[:name_width]:<{name_width}} {short_status:<7}"
            lines.append("|" + content[:inner_width].ljust(inner_width) + "|")
        while len(lines) < 12:
            lines.append("|" + " " * inner_width + "|")
        lines.append("+" + "-" * inner_width + "+")
        panels.append(lines)
    dashboard = ["".join(panel[i] for panel in panels) for i in range(len(panels[0]))]
    dashboard.extend([
        f"ACTIVE PHASE: {active_phase} | CURRENT: {current}",
        f"CHECKED THIS RUN: {checked:,} | SPEED: {rate:.3f} names/sec | PACE: {pace}",
        f"AVAILABLE: {c['AVAILABLE']:,} | TAKEN: {c['TAKEN']:,} | INVALID: {c['INVALID']:,} | ERRORS: {c['ERROR']:,}",
        "Roblox rate limits are respected. HTTP 429 or access blocks stop the scan.",
        "CTRL+C pauses safely. Progress is saved and can be resumed later.",
    ])
    sys.stdout.write("\033[2J\033[H" + "\n".join(dashboard) + "\n")
    sys.stdout.flush()


def record(db, username, status, code, message):
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    db.execute("INSERT OR IGNORE INTO checked VALUES (?, ?, ?, ?, ?)",
               (username, status, code, message[:250], stamp))
    db.commit()
    if status in {"AVAILABLE", "TAKEN", "INVALID", "ERROR"}:
        number = db.execute("SELECT COUNT(*) FROM checked").fetchone()[0]
        with CSV_PATH.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([number, username, "YES" if status == "AVAILABLE" else "NO" if status == "TAKEN" else "UNKNOWN", status, code, message[:250], stamp])



STOP_PATH = OUT / "GLOBAL_STOP"
LOCK_PATH = OUT / "request.lock"


def phase_candidates(phase):
    if phase == "3":
        for chars in product(ALPHABET, repeat=3):
            yield "".join(chars)
    elif phase == "4":
        for chars in product(ALPHABET, repeat=4):
            yield "".join(chars)
    elif phase == "word":
        for path in discover_wordlists():
            yield from dictionary_candidates([path])


def shared_api_check(username, adaptive_delay):
    """Serialize API calls across all phase processes and share one stop flag."""
    OUT.mkdir(exist_ok=True)
    with LOCK_PATH.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        if STOP_PATH.exists():
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
            return "GLOBAL_STOP", "", "Another phase paused the scan"
        lock.seek(0)
        raw = lock.read().strip()
        try:
            last_start = float(raw) if raw else 0.0
        except ValueError:
            last_start = 0.0
        wait = max(MIN_DELAY, adaptive_delay) - (time.time() - last_start)
        if wait > 0:
            time.sleep(wait)
        if STOP_PATH.exists():
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
            return "GLOBAL_STOP", "", "Another phase paused the scan"
        lock.seek(0)
        lock.truncate()
        lock.write(str(time.time()))
        lock.flush()
        result = api_check(username)
        if result[0] in {"RATE_LIMIT", "BLOCKED"}:
            STOP_PATH.write_text(
                f"{result[0]}\n{result[2]}\n", encoding="utf-8"
            )
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        return result


def render_worker(phase_name, rows, checked, current, status_line):
    width = max(34, shutil.get_terminal_size((42, 18)).columns)
    inner = width - 2
    lines = ["+" + "-" * inner + "+",
             "|" + f"DCC / {phase_name}".center(inner) + "|",
             "|" + "NUMBER  USERNAME                 STATUS".ljust(inner)[:inner] + "|",
             "+" + "-" * inner + "+"]
    for number, name, status in rows[-8:]:
        line = f"{number:>6}  {name[:20]:<20}  {status:<8}"
        lines.append("|" + line[:inner].ljust(inner) + "|")
    while len(lines) < 12:
        lines.append("|" + " " * inner + "|")
    lines.append("+" + "-" * inner + "+")
    lines.extend([f"CHECKED THIS RUN: {checked:,}",
                  f"CURRENT: {current}",
                  status_line,
                  "Shared global API pacing is active.",
                  "CTRL+C pauses this worker."])
    sys.stdout.write("\033[2J\033[H" + "\n".join(lines) + "\n")
    sys.stdout.flush()


def wait_resume_after_limit():
    if not STOP_PATH.exists():
        return
    parts = STOP_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
    reason = parts[0].strip() if parts else "RATE_LIMIT"
    retry_after = parts[1].strip() if len(parts) > 1 else ""
    if reason == "BLOCKED":
        raise SystemExit("[DCC] Roblox blocked or challenged requests. Resolve this manually before restarting.")
    delay = 300.0
    if retry_after:
        try:
            delay = max(0.0, float(retry_after))
        except ValueError:
            try:
                retry_time = parsedate_to_datetime(retry_after)
                if retry_time.tzinfo is None:
                    retry_time = retry_time.replace(tzinfo=timezone.utc)
                delay = max(0.0, (retry_time - datetime.now(timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                delay = 300.0
    if delay > 0:
        print(f"[DCC] Roblox requested a pause. Waiting {delay:.0f} seconds before resuming.")
        time.sleep(delay)
    STOP_PATH.unlink(missing_ok=True)


def run_phase_worker(phase):
    phase_names = {"3": "3-CHAR", "4": "4-CHAR", "word": "WORDLIST"}
    phase_name = phase_names[phase]
    OUT.mkdir(exist_ok=True)
    db = setup()
    csv_path = OUT / f"roblox_{phase_name.lower()}_results.csv"
    if not csv_path.exists():
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["number", "username", "available", "status", "api_code", "message", "checked_at"])
    seen = {row[0] for row in db.execute("SELECT username FROM checked WHERE status != 'ERROR'")}
    rows = []
    checked = 0
    adaptive_delay = MIN_DELAY
    stable_streak = 0
    try:
        for username in phase_candidates(phase):
            if username in seen:
                continue
            if STOP_PATH.exists():
                render_worker(phase_name, rows, checked, username, "GLOBAL PAUSE: rate limit or block")
                break
            started = time.monotonic()
            status, code, message = shared_api_check(username, adaptive_delay)
            response_time = time.monotonic() - started
            if status == "GLOBAL_STOP":
                render_worker(phase_name, rows, checked, username, "GLOBAL PAUSE: waiting for manual resume")
                break
            if status in {"RATE_LIMIT", "BLOCKED"}:
                render_worker(phase_name, rows, checked, username, f"GLOBAL STOP: {status}")
                break
            if status == "ERROR" or response_time >= SLOW_RESPONSE_SECONDS:
                adaptive_delay = min(MAX_DELAY, max(adaptive_delay + 0.5, response_time + 0.5))
                stable_streak = 0
            else:
                stable_streak += 1
                if stable_streak >= 10:
                    adaptive_delay = max(MIN_DELAY, adaptive_delay - 0.25)
                    stable_streak = 0
            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
            db.execute("INSERT OR REPLACE INTO checked VALUES (?, ?, ?, ?, ?)",
                       (username, status, code, message[:250], stamp))
            db.commit()
            seen.add(username)
            checked += 1
            total = db.execute("SELECT COUNT(*) FROM checked").fetchone()[0]
            available = "YES" if status == "AVAILABLE" else "NO" if status == "TAKEN" else "UNKNOWN"
            with csv_path.open("a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([total, username, available, status, code, message[:250], stamp])
            rows.append((total, username, status))
            if len(rows) > 8:
                rows.pop(0)
            render_worker(phase_name, rows, checked, username,
                          f"PACE: {adaptive_delay:.2f}s | {status}")
    except KeyboardInterrupt:
        render_worker(phase_name, rows, checked, "paused", "PAUSED BY USER")
    finally:
        db.close()


def run_scan():
    global DB
    DB = setup()
    ensure_default_wordlist()
    files = discover_wordlists()
    print("\nDCC uses Roblox's public username validation endpoint.")
    print("Search order: all 3-character mixes, all 4-character mixes, then wordlists.")
    print("The 4-character phase alone contains 1,679,616 candidates.")
    print("At one request per second, a complete run can take many days.")
    print("Progress is saved locally and resumes after restart.")
    print(f"Wordlists discovered: {len(files)}")
    if files:
        for path in files:
            print(f"  - {path}")
    else:
        print("  Add .txt, .dic or .words files to wordlists/ for real-word candidates.")
    include_four = ask("Include exhaustive 4-character combinations? [Y/n]: ", "y").lower() not in {"n", "no"}
    print("[i] Press CTRL+C to pause. Existing results remain saved.")
    recent_by_phase = {"3-CHAR": [], "4-CHAR": [], "WORDLIST": []}
    checked_this_run = 0
    started = time.perf_counter()
    last_request = 0.0
    adaptive_delay = MIN_DELAY
    stable_streak = 0
    # Cache completed names once instead of querying SQLite for every candidate.
    seen = {row[0] for row in DB.execute("SELECT username FROM checked WHERE status != 'ERROR'")}
    total_number = DB.execute("SELECT COUNT(*) FROM checked").fetchone()[0]
    csv_file = CSV_PATH.open("a", newline="", encoding="utf-8")
    csv_writer = csv.writer(csv_file)
    try:
        for username, phase in candidate_stream(include_four):
            if username in seen:
                continue
            wait = adaptive_delay - (time.monotonic() - last_request)
            while wait > 0:
                phase_key = "3-CHAR" if phase == "3-CHAR" else "4-CHAR" if phase == "4-CHAR" else "WORDLIST"
                render_dashboard(recent_by_phase, checked_this_run, started, username, phase,
                                 f"GREEN ZONE / NEXT CHECK IN {wait:.1f}s")
                time.sleep(min(0.25, wait))
                wait = adaptive_delay - (time.monotonic() - last_request)

            request_started = time.monotonic()
            status, code, message = api_check(username)
            response_time = time.monotonic() - request_started
            last_request = time.monotonic()
            if status in {"ERROR", "RATE_LIMIT", "BLOCKED"} or response_time >= SLOW_RESPONSE_SECONDS:
                adaptive_delay = min(MAX_DELAY, max(adaptive_delay + 0.5, response_time + 0.5))
                stable_streak = 0
            else:
                stable_streak += 1
                if stable_streak >= 10 and adaptive_delay > MIN_DELAY:
                    adaptive_delay = max(MIN_DELAY, adaptive_delay - 0.25)
                    stable_streak = 0
            if status == "RATE_LIMIT":
                print(f"\n[!] Roblox rate-limited the scanner. Retry-After: {message or 'not supplied'}.")
                print("[i] Scan paused safely. Run it later to resume.")
                break
            if status == "BLOCKED":
                print("\n[!] Roblox returned an access challenge or blocked this request.")
                print("[i] DCC will not try to bypass it. Scan stopped.")
                break
            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
            DB.execute("INSERT OR REPLACE INTO checked VALUES (?, ?, ?, ?, ?)",
                       (username, status, code, message[:250], stamp))
            DB.commit()
            seen.add(username)
            checked_this_run += 1
            total_number += 1
            number = total_number
            csv_writer.writerow([number, username,
                                 "YES" if status == "AVAILABLE" else "NO" if status == "TAKEN" else "UNKNOWN",
                                 status, code, message[:250], stamp])
            if checked_this_run % 5 == 0 or status == "AVAILABLE":
                csv_file.flush()
            phase_key = "3-CHAR" if phase == "3-CHAR" else "4-CHAR" if phase == "4-CHAR" else "WORDLIST"
            recent_by_phase[phase_key].append((number, username, "YES" if status == "AVAILABLE" else "NO" if status == "TAKEN" else "UNKNOWN", status))
            if len(recent_by_phase[phase_key]) > 8:
                recent_by_phase[phase_key].pop(0)
            if checked_this_run % 5 == 0 or status == "AVAILABLE":
                render_dashboard(recent_by_phase, checked_this_run, started, username, phase, f"GREEN ZONE / {adaptive_delay:.2f}s interval")
        else:
            print("\n[+] All configured candidate sources completed.")
    except KeyboardInterrupt:
        print("\n[!] Paused by user. Progress is saved.")
    csv_file.flush()
    csv_file.close()
    print(f"[+] Results CSV: {CSV_PATH}")
    print(f"[+] Database: {DB_PATH}")
    print("[+] Run the scanner again to resume. Previously checked names are skipped.")
    DB.close()


def show_results():
    db = setup()
    c = counts(db)
    total = sum(c.values())
    print(f"\nChecked: {total:,}")
    for key, value in c.items():
        print(f"{key:>10}: {value:,}")
    print(f"CSV: {CSV_PATH}")
    db.close()


def main():
    show_banner()
    while True:
        print("\n  [1] Start / resume Roblox availability scan")
        print("  [2] Show scan statistics")
        print("  [3] Show wordlist directory")
        print("  [0] Exit")
        choice = input("\n  DCC > ").strip().lower()
        if choice in {"1", "start_lookup"}:
            run_scan()
        elif choice == "2":
            show_results()
        elif choice == "3":
            WORDLIST_DIR.mkdir(exist_ok=True)
            print(f"\nAdd wordlists here: {WORDLIST_DIR.resolve()}")
            for path in discover_wordlists():
                print(f"  {path} ({path.stat().st_size:,} bytes)")
        elif choice in {"0", "exit", "quit"}:
            print("[+] Bye.")
            break
        else:
            print("[!] Choose 1, 2, 3 or 0.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DCC Roblox Username Scanner")
    parser.add_argument("--worker", choices=("3", "4", "word"))
    parser.add_argument("--prepare-wordlist", action="store_true")
    parser.add_argument("--wait-resume", action="store_true")
    args = parser.parse_args()
    try:
        if args.wait_resume:
            wait_resume_after_limit()
        elif args.prepare_wordlist:
            OUT.mkdir(exist_ok=True)
            WORDLIST_DIR.mkdir(exist_ok=True)
            db = setup()
            db.close()
            ensure_default_wordlist()
        elif args.worker:
            run_phase_worker(args.worker)
        else:
            main()
    except KeyboardInterrupt:
        print("\n[!] Stopped. Saved progress remains available.")
