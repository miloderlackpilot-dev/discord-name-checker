#!/usr/bin/env python3
"""DCC: Discord Candidate Curator. Local generation and manual review."""
from itertools import product
from pathlib import Path
import csv
import re
import time

from banner import show_banner

OUT = Path("output")
OUT.mkdir(exist_ok=True)
ALLOWED = set("abcdefghijklmnopqrstuvwxyz0123456789_.")
USERNAME_RE = re.compile(r"^[a-z0-9_.]{2,32}$")


def ask(prompt, default=""):
    value = input(prompt).strip()
    return value or default


def validate_username(name):
    """Check local syntax only, never account availability."""
    name = name.lower()
    if not 2 <= len(name) <= 32:
        return False, "length must be 2-32"
    if not USERNAME_RE.fullmatch(name):
        return False, "unsupported character"
    if ".." in name:
        return False, "consecutive periods"
    if name in {"everyone", "here"} or "discord" in name:
        return False, "reserved/disallowed term"
    return True, "syntax OK"


def generate():
    chars = ask("\nCharacters (default: a-z and 0-9): ",
                "abcdefghijklmnopqrstuvwxyz0123456789").lower()
    chars = "".join(dict.fromkeys(chars))
    if not chars:
        print("[!] Character set cannot be empty.")
        return
    invalid = sorted(set(chars) - ALLOWED)
    if invalid:
        print("[!] Unsupported characters: " + " ".join(repr(c) for c in invalid))
        print("[!] Allowed: a-z, 0-9, underscore and period.")
        return
    try:
        length = int(ask("Username length [3]: ", "3"))
        if not 2 <= length <= 8:
            raise ValueError
    except ValueError:
        print("[!] Length must be between 2 and 8.")
        return

    total = len(chars) ** length
    print(f"\n[+] Character set: {chars}")
    print(f"[+] Raw combinations: {total:,}")
    print("[+] Filtering syntax-invalid candidates locally.")
    stamp = time.strftime("%Y%m%d_%H%M%S")
    filename = OUT / f"candidates_{length}char_{stamp}.csv"
    start = time.perf_counter()
    generated = kept = 0
    with filename.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["username", "syntax", "availability"])
        for combo in product(chars, repeat=length):
            generated += 1
            candidate = "".join(combo)
            valid, reason = validate_username(candidate)
            if valid:
                writer.writerow([candidate, reason, "NOT_CHECKED"])
                kept += 1
            if generated % 100_000 == 0:
                print(f"[*] Scanned {generated:,}/{total:,}, kept {kept:,}",
                      end="\r", flush=True)
    elapsed = time.perf_counter() - start
    speed = generated / elapsed if elapsed else generated
    print(f"\n[+] Finished: {generated:,} combinations, {kept:,} valid.")
    print(f"[+] Local processing speed: {speed:,.0f}/s")
    print(f"[+] Saved: {filename}")
    print("[!] No Discord requests were sent.")


def choose_candidate_file():
    files = sorted(OUT.glob("candidates_*.csv"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        print("[!] No candidate CSV found. Generate a list first.")
        return None
    print("\nCandidate files:")
    for index, path in enumerate(files, 1):
        print(f"  [{index}] {path.name} ({path.stat().st_size:,} bytes)")
    try:
        choice = int(ask("Select file [1]: ", "1"))
        return files[choice - 1]
    except (ValueError, IndexError):
        print("[!] Invalid selection.")
        return None


def start_lookup():
    """Manually review candidates and persist each user-confirmed result."""
    source_files = list(OUT.glob("candidates_*.csv"))
    if not source_files:
        print("\\n[!] No candidate list exists yet.")
        create = ask("[?] Generate a candidate list now? [Y/n]: ", "y").lower()
        if create not in {"y", "yes"}:
            print("[*] Lookup cancelled. Generate candidates with option 1.")
            return
        generate()
    source = choose_candidate_file()
    if source is None:
        print("[!] No usable candidate file selected.")
        return
    results_file = OUT / f"lookup_{source.stem}.csv"
    processed = set()
    if results_file.exists():
        with results_file.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row.get("status") in {"AVAILABLE", "TAKEN", "UNKNOWN"}:
                    processed.add(row.get("username", ""))

    new_file = not results_file.exists()
    with results_file.open("a", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        if new_file:
            writer.writerow(["username", "status", "reviewed_at"])
        with source.open(newline="", encoding="utf-8") as candidates:
            reader = csv.DictReader(candidates)
            print("\n[+] Manual review started.")
            print("[+] Check each name yourself in Discord, then record the result.")
            print("[+] a = available, t = taken, u = unknown, s = skip, q = stop")
            for row in reader:
                username = row.get("username", "").strip()
                if not username or username in processed:
                    continue
                print(f"\nUsername: {username}")
                choice = input("[a/t/u/s/q] > ").strip().lower()
                if choice == "q":
                    print("[+] Session paused. Your progress is saved.")
                    break
                statuses = {"a": "AVAILABLE", "t": "TAKEN", "u": "UNKNOWN"}
                if choice == "s":
                    continue
                if choice not in statuses:
                    print("[!] Enter a, t, u, s or q.")
                    continue
                status = statuses[choice]
                writer.writerow([username, status, time.strftime("%Y-%m-%d %H:%M:%S")])
                output.flush()
                processed.add(username)
                print(f"[+] Saved: {status}")
            else:
                print("\n[+] Reached end of candidate list.")
    print(f"[+] Results: {results_file}")
    print("[!] These statuses are based on your manual checks, not automatic Discord lookups.")


def inspect_csv():
    files = sorted(OUT.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        print("[!] No CSV files found.")
        return
    for index, path in enumerate(files, 1):
        print(f"  [{index}] {path.name} ({path.stat().st_size:,} bytes)")
    try:
        path = files[int(ask("Select file [1]: ", "1")) - 1]
    except (ValueError, IndexError):
        print("[!] Invalid selection.")
        return
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    print(f"\n[+] {path.name}: {len(rows):,} rows")
    for row in rows[:20]:
        print("    " + str(row))


def main():
    show_banner()
    while True:
        print("\n  [1] Generate username candidates")
        print("  [2] Inspect a CSV file")
        print("  [3] Start manual lookup")
        print("  [4] Show output directory")
        print("  [0] Exit")
        choice = input("\n  DCC > ").strip().lower()
        if choice == "1":
            generate()
        elif choice == "2":
            inspect_csv()
        elif choice in {"3", "start_lookup"}:
            start_lookup()
        elif choice == "4":
            print(f"\n[+] Output directory: {OUT.resolve()}")
            for item in sorted(OUT.glob("*.csv")):
                print(f"    {item.name} ({item.stat().st_size:,} bytes)")
        elif choice in {"0", "exit", "quit"}:
            print("[+] Bye.")
            break
        else:
            print("[!] Unknown command. Use start_lookup or a menu number.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Stopped by user. Saved results remain in output/.")
