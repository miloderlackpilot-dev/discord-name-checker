# DCC | Roblox Username Scanner

Run on iSH:

    cd discord-name-checker
    git pull
    python3 main.py

No manual wordlist installation is needed. On first scan, DCC automatically downloads a starter English dictionary into wordlists/. If the download fails, the combination scan still works. Extra .txt, .dic, and .words files can still be added optionally.

Search order:
1. All 3-character combinations using abcdefghijklmnopqrstuvwxyz0123456789.
2. All 4-character combinations, if enabled.
3. Words from the automatically downloaded dictionary and any optional local wordlists.

The live table redraws in place with a fixed height of ten rows. It does not keep adding rows below itself.

DCC uses Roblox's username validation endpoint. Requests are sequential with a one-second minimum delay. It stops on rate limits or access challenges instead of bypassing them.

Results and progress:
- output/roblox_results.csv
- output/roblox_scan.sqlite3
- wordlists/english_words.txt

Press CTRL+C to pause. Run DCC again to resume.
