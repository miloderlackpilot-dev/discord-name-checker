#!/usr/bin/env python3
"""DCC: Discord Combination Checker. Offline username candidate generator."""
from itertools import product
from pathlib import Path
import csv
import time

from banner import show_banner

OUT = Path("output")
OUT.mkdir(exist_ok=True)

def ask(prompt, default=""):
    value = input(prompt).strip()
    return value or default

def generate():
    chars = ask("\nCharacters to use (e.g. abc123): ")
    if not chars:
        print("[!] Character set cannot be empty.")
        return
    chars = "".join(dict.fromkeys(chars))
    length_raw = ask("Username length [3]: ", "3")
    try:
        length = int(length_raw)
        if not 1 <= length <= 8:
            raise ValueError
    except ValueError:
        print("[!] Length must be between 1 and 8.")
        return

    total = len(chars) ** length
    print(f"\n[+] Character set: {chars}")
    print(f"[+] Unique characters: {len(chars)}")
    print(f"[+] Candidates: {total:,}")
    if total > 2_000_000:
        confirm = ask("[!] Large run. Continue? [y/N]: ").lower()
        if confirm != "y":
            return

    filename = OUT / f"candidates_{length}char_{int(time.time())}.csv"
    start = time.perf_counter()
    count = 0
    with filename.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["username_candidate"])
        for combo in product(chars, repeat=length):
            writer.writerow(["".join(combo)])
            count += 1
            if count % 100_000 == 0:
                print(f"[*] Generated {count:,}/{total:,}", end="\r", flush=True)

    elapsed = time.perf_counter() - start
    speed = count / elapsed if elapsed else count
    print(f"\n[+] Done. {count:,} candidates in {elapsed:.2f}s")
    print(f"[+] Average: {speed:,.0f} candidates/s")
    print(f"[+] Saved: {filename}")

def main():
    show_banner()
    while True:
        print("\n  [1] Generate custom username combinations")
        print("  [2] Show output directory")
        print("  [0] Exit")
        choice = input("\n  DCC > ").strip()
        if choice == "1":
            generate()
        elif choice == "2":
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
