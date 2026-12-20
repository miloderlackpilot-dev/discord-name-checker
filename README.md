# DCC | Discord Candidate Curator

A lightweight, offline Discord username candidate generator for Python 3 on iSH (iPadOS). No third-party dependencies.

## iSH setup

```sh
apk update
apk add python3 git
git clone https://github.com/miloderlackpilot-dev/discord-name-checker.git
cd discord-name-checker
python3 main.py
```

If you already cloned the repository, update it first:

```sh
cd discord-name-checker
git pull
python3 main.py
```

## Features

- Crimson Eye inspired ASCII startup banner.
- Custom character sets, such as `abc123`.
- Configurable candidate length from 2 to 8 characters.
- Fast local generation using `itertools.product`.
- Local syntax filtering for documented username character and length rules.
- CSV export to `output/`.
- Inspect generated candidate files from the menu.
- Standard-library only.

## Output format

Each CSV row contains:

- `username`: generated candidate.
- `syntax`: whether it passes DCC's local syntax checks.
- `availability`: always `NOT_CHECKED`.

## Important

DCC does **not** check whether a username is currently available. Syntax-valid does not mean available, claimable, or guaranteed to be accepted. Discord does not provide a public endpoint for bulk availability checks. DCC sends no requests to Discord and does not use account tokens or private endpoints.

DCC filters against the documented character set (a-z, 0-9, underscore and period), 2-32 character length, and consecutive-period restriction. Discord may apply additional policy and anti-abuse restrictions.

## Run

```sh
python3 main.py
```
