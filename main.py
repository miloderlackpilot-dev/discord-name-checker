#!/usr/bin/env python3
"""DCC: Discord Candidate Curator. Local-only username candidate generator."""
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
    """Check documented username syntax only, never account availability."""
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
    generated = 0
    kept = 0
    with filename.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["username", "syntax", "availability"])
        for combo in product(chars, repeat=length):
            generated += 1
            candidate = "".join(combo)
            valid, reason = validate_username(candidate)
            if not valid:
                continue
            writer.writerow([candidate, reason, "NOT_CHECKED"])
            kept += 1
            if generated % 100_000 == 0:
                print(f"[*] Scanned {generated:,}/{total:,}, kept {kept:,}",
                      end="\r", flush=True)

    elapsed = time.perf_counter() - start
    speed = generated / elapsed if elapsed else generated
    print(f"\n[+] Finished: {generated:,} combinations processed.")
    print(f"[+] Syntax-valid candidates: {kept:,}")
    print(f"[+] Local processing speed: {speed:,.0f}/s")
    print(f"[+] Saved: {filename}")
    print("[!] Availability is NOT_CHECKED. No Discord requests were sent.")


def inspect_csv():
    files = sorted(OUT.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        print("[!] No candidate CSV found. Generate a list first.")
        return
    print("\nAvailable candidate files:")
    for index, path in enumerate(files, 1):
        print(f"  [{index}] {path.name} ({path.stat().st_size:,} bytes)")
    try:
        choice = int(ask("Select file [1]: ", "1"))
        path = files[choice - 1]
    except (ValueError, IndexError):
        print("[!] Invalid selection.")
        return
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    print(f"\n[+] File: {path.name}")
    print(f"[+] Candidates: {len(rows):,}")
    print("[+] Availability field: NOT_CHECKED")
    print("[+] Example candidates:")
    for row in rows[:20]:
        print("    " + row["username"])


def main():
    show_banner()
    while True:
        print("\n  [1] Generate username candidates")
        print("  [2] Inspect a candidate list")
        print("  [3] Show output directory")
        print("  [0] Exit")
        choice = input("\n  DCC > ").strip()
        if choice == "1":
            generate()
        elif choice == "2":
            inspect_csv()
        elif choice == "3":
            print(f"\n[+] Output directory: {OUT.resolve()}")
            for item in sorted(OUT.glob("*.csv")):
                print(f"    {item.name} ({item.stat().st_size:,} bytes)")
        elif choice == "0":
            print("[+] Bye.")
            break
        else:
            print("[!] Unknown option.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Stopped by user.")
