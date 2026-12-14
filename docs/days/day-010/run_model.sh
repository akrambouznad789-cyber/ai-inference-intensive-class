#!/bin/bash
# run_model.sh: load a model in a background process, report the RAM it holds and how long it took to load,
# then kill it and check that Linux got the RAM back.
# Lab 2's question: does the disk the model is stored on change the RAM it takes, or only its load time?
#
# Usage, from a folder that holds this script and hold_model.py (the loader of Day 8):
#     ./run_model.sh $HOME/models/llama3.2-3b.gguf                  # Linux's own disk
#     ./run_model.sh /mnt/c/Users/Admin/.ollama/models/blobs/...    # Windows' disk, seen through /mnt/c
set -euo pipefail    # stop at the first failed command, unset variable or failed pipe

model="$1"           # the first word typed after the script's name
[ -f "$model" ] || { echo "no model file at: $model" >&2; exit 1; }    # a wrong path stops here, with a clear message, before any loader starts

linux_ram_available_gb() {    # RAM a new program could get in Linux; /proc/meminfo counts in KiB
    awk '/MemAvailable/ { printf "%.2f", $2 * 1024 / 1e9 }' /proc/meminfo
}

held_by_pid_gb() {            # RAM a process holds (RSS); ps counts in KiB, and finds nothing once the process is gone
    local rss_kib
    rss_kib=$(ps -o rss= -p "$1" || echo 0)
    echo "$rss_kib" | awk '{ printf "%.2f", $1 * 1024 / 1e9 }'    # KiB x 1024 = bytes, / 1e9 = GB
}

report() {                    # one line: the moment, what the loader holds, what Linux has left
    printf '%-13s %-24s Linux RAM available %s GB%s\n' "$1" "$2" "$(linux_ram_available_gb)" "${3:-}"
}

echo "model file:   $model"
report "before" "no loader yet"

python3 hold_model.py "$model" > loader.log &    # & : bash starts the loader and goes on at once
pid=$!                                            # $! : the PID of what & just started
trap 'kill "$pid" 2>/dev/null || true' EXIT       # if the script stops early (Ctrl+C, an error), the RAM is freed
report "just started" "PID $pid holds $(held_by_pid_gb "$pid") GB"

until grep -q loaded loader.log; do              # the loader writes "loaded ... in N s" once it has read the whole file
    kill -0 "$pid" 2>/dev/null || { echo "the loader stopped early: see loader.log" >&2; exit 1; }
    sleep 0.5
done
load_seconds=$(awk '{ print $(NF-3) }' loader.log)    # "loaded 2019377376 bytes in 9.20 s, PID 676": 4th word from the end
report "loaded" "PID $pid holds $(held_by_pid_gb "$pid") GB" "   load time $load_seconds s"

kill "$pid"                                       # SIGTERM: the loader ends, the kernel takes its RAM back
wait "$pid" 2>/dev/null || true                   # kill only sends the signal: wait until the process is really gone
report "after kill" "PID $pid holds $(held_by_pid_gb "$pid") GB"
