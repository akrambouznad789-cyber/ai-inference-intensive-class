#!/bin/bash
# watch_model.sh: load a model in a background process, watch Linux's RAM every half second,
# then kill the process and watch the RAM come back. Each sample goes to the screen and to memory_log.csv.
#
# Usage, from the folder that holds this script and hold_model.py (the loader of Day 8):
#     ./watch_model.sh $HOME/models/llama3.2-3b.gguf
set -euo pipefail    # stop at the first failed command, unset variable or failed pipe

model="$1"           # the first word typed after the script's name
log="memory_log.csv"
pid=""               # the loader's PID, once it runs
phase="before"

ram_available_gb() {     # RAM a new program could get; /proc/meminfo counts in KiB
    awk '/MemAvailable/ { printf "%.2f", $2 * 1024 / 1e9 }' /proc/meminfo
}

held_by_loader_gb() {    # RAM the loader holds (RSS, in KiB): 0 before it starts and once it is gone
    local rss_kib=0
    if [ -n "$pid" ]; then rss_kib=$(ps -o rss= -p "$pid" || echo 0); fi
    echo "$rss_kib" | awk '{ printf "%.2f", $1 * 1024 / 1e9 }'
}

sample() {               # one line on the screen, one line added to the log, then wait 0.5 s
    local seconds available held
    seconds=$(echo "$EPOCHREALTIME $start" | awk '{ printf "%.1f", $1 - $2 }')
    available=$(ram_available_gb)
    held=$(held_by_loader_gb)
    printf '%5s s   RAM available %s GB   held by the loader %s GB   %s\n' "$seconds" "$available" "$held" "$phase"
    echo "$seconds,$available,$held,$phase" >> "$log"    # >> : add a line at the end
    sleep 0.5
}

echo "seconds,ram_available_gb,held_by_loader_gb,phase" > "$log"    # > : a new file, its first line
start=$EPOCHREALTIME
sample; sample

python3 hold_model.py "$model" > loader.log &    # & : start the loader in the background, go on
pid=$!                                          # $! : the PID of what & just started
trap 'kill "$pid" 2>/dev/null || true' EXIT     # if the script stops early (Ctrl+C, an error), free the RAM
echo "started the loader: PID $pid"

phase="loading"
until grep -q loaded loader.log; do
    kill -0 "$pid" 2>/dev/null || { echo "the loader stopped early: see loader.log" >&2; exit 1; }
    sample
done
cat loader.log

phase="holding"
for i in 1 2 3 4 5 6 7 8 9 10; do sample; done    # 10 samples, about 5 s

kill "$pid"                                       # SIGTERM: the loader ends, the kernel takes its RAM back
echo "kill $pid"
phase="after kill"
for i in 1 2 3 4 5 6; do sample; done

echo "saved: $log"
