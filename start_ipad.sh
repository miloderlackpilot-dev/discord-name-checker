#!/bin/sh
set -eu

if ! command -v tmux >/dev/null 2>&1; then
    echo "[DCC] Installing tmux for iSH..."
    apk add --no-cache tmux
fi

if tmux has-session -t DCC 2>/dev/null; then
    if [ -f output/GLOBAL_STOP ]; then
        tmux kill-session -t DCC
    else
        exec tmux attach-session -t DCC
    fi
fi

mkdir -p output wordlists
python3 main.py --wait-resume
python3 main.py --prepare-wordlist

tmux new-session -d -s DCC -c "$PWD" "python3 main.py --worker 3"
tmux split-window -h -t DCC:0 -c "$PWD" "python3 main.py --worker 4"
tmux split-window -v -t DCC:0.1 -c "$PWD" "python3 main.py --worker word"
tmux select-layout -t DCC:0 tiled
tmux set-option -t DCC mouse on
tmux set-option -t DCC status on
exec tmux attach-session -t DCC
