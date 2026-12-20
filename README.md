# DCC | Roblox Username Scanner

A terminal-based Roblox username candidate scanner for Python 3 and iSH. It uses Roblox's publicly documented username validation endpoint, makes requests sequentially, saves every result locally, and resumes without rechecking completed names.

## Install / update on iSH

```sh
cd discord-name-checker
git pull
python3 main.py
```

No third-party Python packages are required.

## Search order

DCC always uses the character set:

`abcdefghijklmnopqrstuvwxyz0123456789`

1. All 3-character combinations, including mixed letters and digits.
2. All 4-character combinations if you confirm that phase.
3. Words and username candidates from every `.txt`, `.dic`, and `.words` file in `wordlists/`.

Roblox username rules still apply. Locally invalid candidates are not sent.

## Live availability checks

DCC queries the documented Roblox endpoint:

`https://auth.roblox.com/v1/usernames/validate`

It sends one request at a time with a minimum one-second interval. It does not use account cookies, passwords, API keys, or private endpoints. If Roblox responds with a rate limit or access challenge, DCC stops instead of bypassing it.

The result table distinguishes:
- `AVAILABLE`: Roblox validation returned code 0.
- `TAKEN`: Roblox validation returned code 1.
- `INVALID`: Roblox rejected the username for another validation reason.
- `ERROR`: network or unexpected HTTP error. Review the message before treating it as a result.

Availability can change at any time. Confirm a candidate in Roblox before relying on it.

## Progress and files

- `output/roblox_results.csv`: append-only results table.
- `output/roblox_scan.sqlite3`: persistent scan state, used to skip checked names.
- `wordlists/`: place dictionary files here.

Run DCC again to resume. Press CTRL+C to pause safely.
