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


WORDLIST_DIR = Path("wordlists")
WORDLIST_DIR.mkdir(exist_ok=True)
WORD_EXTENSIONS = {".txt", ".dic", ".words"}


def find_wordlists():
    found = set(WORDLIST_DIR.rglob("*"))
    system_dict = Path("/usr/share/dict/words")
    if system_dict.is_file():
        found.add(system_dict)
    return sorted(p for p in found if p.is_file() and
                  (p.suffix.lower() in WORD_EXTENSIONS or p.name == "words"))


def generate_from_dictionaries():
    files = find_wordlists()
    if not files:
        print("\\n[!] No dictionary files found.")
        print(f"[i] Put .txt, .dic or .words files in: {WORDLIST_DIR}/")
        print("[i] Optional Alpine system dictionary: /usr/share/dict/words")
        return
    print("\\nDictionary sources:")
    for index, path in enumerate(files, 1):
        print(f"  [{index}] {path} ({path.stat().st_size:,} bytes)")
    selected = ask("Use all files? [Y/n]: ", "y").lower()
    if selected not in {"y", "yes"}:
        try:
            number = int(ask("Select file number: "))
            files = [files[number - 1]]
        except (ValueError, IndexError):
            print("[!] Invalid selection.")
            return

    candidates = set()
    words_read = 0
    for path in files:
        try:
            with path.open("r", encoding="utf-8", errors="ignore") as handle:
                for line in handle:
                    word = line.strip().lower()
                    words_read += 1
                    if validate_username(word)[0]:
                        candidates.add(word)
        except OSError as exc:
            print(f"[!] Could not read {path}: {exc}")

    ordered = sorted(candidates, key=lambda word: (len(word) != 3, len(word), word))
    if not ordered:
        print("[!] No valid username candidates found in these dictionaries.")
        return
    stamp = time.strftime("%Y%m%d_%H%M%S")
    filename = OUT / f"candidates_dictionary_{stamp}.csv"
    with filename.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["username", "syntax", "availability"])
        for word in ordered:
            writer.writerow([word, "syntax OK", "NOT_CHECKED"])
    three = sum(len(word) == 3 for word in ordered)
    print(f"\\n[+] Dictionary lines read: {words_read:,}")
    print(f"[+] Unique valid candidates: {len(ordered):,}")
    print(f"[+] Three-character priority candidates: {three:,}")
    print(f"[+] Saved: {filename}")


def tracking_summary(source):
    result = OUT / f"lookup_{source.stem}.csv"
    counts = {"AVAILABLE": 0, "TAKEN": 0, "UNKNOWN": 0, "SKIPPED": 0}
    if result.exists():
        with result.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                status = row.get("status", "")
                if status in counts:
                    counts[status] += 1
    total = sum(counts.values())
    print(f"[TRACK] Reviewed: {total:,} | Available: {counts['AVAILABLE']:,} | "
          f"Taken: {counts['TAKEN']:,} | Unknown: {counts['UNKNOWN']:,} | "
          f"Skipped: {counts['SKIPPED']:,}")



def render_live_table(rows, scanned, total, kept, started):
    """Refresh a compact live terminal table. Availability is never guessed."""
    elapsed = max(time.perf_counter() - started, 0.001)
    rate = scanned / elapsed
    print("\\033[2J\\033[H", end="")
    print("\033[91m╔══════════════════════════════════════════════════════════════╗")
    print("║                         DCC LIVE SCAN                        ║")
    print("╠════════════╦══════════════════════╦══════════════╦════════════╣")
    print("║ NUMBER     ║ NAME                 ║ AVAILABLE    ║ STATUS     ║")
    print("╠════════════╬══════════════════════╬══════════════╬════════════╣")
    for number, name in rows[-10:]:
        print(f"║ {number:<10} ║ {name:<20} ║ {'UNKNOWN':<12} ║ {'GENERATED':<10} ║")
    print("╚════════════╩══════════════════════╩══════════════╩════════════╝\033[0m")
    print(f" SCANNED: {scanned:,}/{total:,} | VALID: {kept:,} | SPEED: {rate:,.0f}/s")
    print(" AVAILABLE: NOT VERIFIED. DCC performs local syntax checks only.")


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
    if total > 2_000_000:
        print(f"\\n[!] Refusing {total:,} combinations. This is too large for an iSH terminal scan.")
        print("[i] Use length 3 or 4, or import a wordlist for longer names.")
        return
    print(f"\n[+] Character set: {chars}")
    print(f"[+] Raw combinations: {total:,}")
    print("[+] Filtering syntax-invalid candidates locally.")
    stamp = time.strftime("%Y%m%d_%H%M%S")
    filename = OUT / f"candidates_{length}char_{stamp}.csv"
    start = time.perf_counter()
    generated = kept = 0
    live_rows = []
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
                live_rows.append((kept, candidate))
            if generated % 250 == 0:
                render_live_table(live_rows, generated, total, kept, start)
    elapsed = time.perf_counter() - start
    speed = generated / elapsed if elapsed else generated
    render_live_table(live_rows, generated, total, kept, start)
    print(f"\\n[+] Finished: {generated:,} combinations, {kept:,} valid.")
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
        create = ask("[?] Create candidates now? [Y/n]: ", "y").lower()
        if create not in {"y", "yes"}:
            print("[*] Lookup cancelled. Generate candidates with option 1 or 2.")
            return
        method = ask("[1] Character combinations  [2] Dictionary files: ", "2")
        if method == "1":
            generate()
        else:
            generate_from_dictionaries()
    source = choose_candidate_file()
    if source is None:
        print("[!] No usable candidate file selected.")
        return
    results_file = OUT / f"lookup_{source.stem}.csv"
    processed = set()
    if results_file.exists():
        with results_file.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row.get("status") in {"AVAILABLE", "TAKEN", "UNKNOWN", "SKIPPED"}:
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
            tracking_summary(source)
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
                    status = "SKIPPED"
                elif choice in statuses:
                    status = statuses[choice]
                else:
                    print("[!] Enter a, t, u, s or q.")
                    continue
                writer.writerow([username, status, time.strftime("%Y-%m-%d %H:%M:%S")])
                output.flush()
                processed.add(username)
                print(f"[+] Saved: {status}")
                tracking_summary(source)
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
        print("\\n  [1] Generate combinations")
        print("  [2] Generate from dictionaries")
        print("  [3] Start lookup / resume tracking")
        print("  [4] Inspect CSV files")
        print("  [5] Show output directory")
        print("  [0] Exit")
        choice = input("\n  DCC > ").strip().lower()
        if choice == "1":
            generate()
        elif choice == "2":
            generate_from_dictionaries()
        elif choice in {"3", "start_lookup"}:
            start_lookup()
        elif choice == "4":
            inspect_csv()
        elif choice == "5":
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
