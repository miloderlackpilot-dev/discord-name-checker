# DCC | Discord Candidate Curator

Offline username candidate generator and manual review tracker for Python 3 on iSH. Standard library only.

## Update and run on iSH

```sh
cd discord-name-checker
git pull
python3 main.py
```

## Candidate sources

1. **Character combinations:** generate candidates from a custom character set. Lengths 2-8 are supported.
2. **Dictionary files:** put wordlists in `wordlists/`. DCC reads `.txt`, `.dic`, and `.words` files, plus `/usr/share/dict/words` if present. It can read all discovered files or one selected file.
3. Dictionary candidates are deduplicated and sorted with three-character names first, then longer candidates.

There is no universal dictionary bundle included. Add dictionaries you are licensed and permitted to use to `wordlists/`.

## Lookup and progress tracking

Enter `start_lookup` at the DCC prompt. If no candidate list exists, DCC offers to create one from combinations or dictionary files.

The review workflow records your manual result in `output/lookup_*.csv`:
- `a`: available (you verified it manually)
- `t`: taken (you verified it manually)
- `u`: unknown
- `s`: skipped, recorded so it will not appear again
- `q`: pause. Progress remains saved.

DCC displays a running count of reviewed, available, taken, unknown, and skipped candidates. It resumes by skipping recorded entries.

## Important limits

DCC does not automatically query Discord or monitor username availability. Discord does not provide a public bulk availability API. Status values are user-entered manual observations, not live or guaranteed results. DCC sends no Discord requests and uses no account tokens or private endpoints.

Local syntax filtering is a convenience only. Discord may apply additional eligibility and policy rules.
