# DCC | Roblox Username Scanner

## iPad / iSH setup

In iSH, run:

    apk update
    apk add git python3
    git clone https://github.com/miloderlackpilot-dev/discord-name-checker.git
    cd discord-name-checker

To update an existing checkout:

    cd discord-name-checker
    git pull

## Three independent phase terminals

Start the iPad layout with:

    sh start_ipad.sh

The launcher installs tmux if it is missing, then opens three panes:

- DCC-3: 3-character combinations.
- DCC-4: 4-character combinations.
- DCC-W: dictionary words.

Each pane runs its own Python worker and maintains its own live table. All workers share the same SQLite progress database and a single global request lock. This prevents the three panes from multiplying the request rate. Requests remain sequential across the whole DCC session, with at least a one-second interval between request starts.

If Roblox returns HTTP 429, all workers stop. The launcher waits for the server's Retry-After value before resuming. If Roblox blocks or challenges requests, DCC stops and requires manual review. It does not reboot to bypass limits.

Use iSH in landscape for more room. To detach from tmux without stopping workers, press Ctrl+B, then D. Reattach by running:

    tmux attach -t DCC

To stop the whole session, detach and run:

    tmux kill-session -t DCC

## Wordlists

No manual wordlist installation is needed. On first launch, DCC downloads a starter English dictionary into wordlists/. If the download fails, the combination workers still run. Extra .txt, .dic, and .words files can be added to wordlists/.

## Results and progress

- output/roblox_scan.sqlite3, shared progress database.
- output/roblox_3-char_results.csv, 3-character results.
- output/roblox_4-char_results.csv, 4-character results.
- output/roblox_wordlist_results.csv, wordlist results.

Progress is saved after every check. Restarting DCC skips completed names.
