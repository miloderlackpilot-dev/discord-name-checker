# DCC | Discord Combination Checker

A lightweight, offline candidate generator for custom short username combinations. Designed for Python 3 on iSH (iPadOS), with no third-party dependencies.

## iSH setup

Install Git and Python:

```sh
apk update
apk add python3 git
```

Clone and run:

```sh
git clone https://github.com/miloderlackpilot-dev/discord-name-checker.git
cd discord-name-checker
python3 main.py
```

## Features

- Crimson Eye inspired ANSI/ASCII startup banner.
- Custom character sets, such as `abc123`.
- Configurable candidate length, default is 3.
- Efficient generation using Python's `itertools.product`.
- Progress output for large runs.
- CSV export to the `output/` directory.
- Standard-library only. No pip installs required.

## Important scope

DCC currently generates candidate strings locally. It does not determine whether a Discord username is available. The generated list is not a reservation or availability guarantee. It does not use account tokens, private endpoints, or automated mass requests to Discord.

## Example

Enter `abc` as the character set and `3` as the length. DCC generates all 27 possible combinations and saves them as a CSV file.

## Run

```sh
python3 main.py
```
