#!/usr/bin/env bash
# Replay against a local, emulated RC1 flash fixture with Hunt installed.
# Usage: bash check_alerts.sh emulator sdk-root bootrom flash busy.pgm output-dir [transient-emulator]
set -euo pipefail
emu=$1 root=$2 rom=$3 flash=$4 scene=$5 out=$6
mkdir -p "$out"
run_case() {
    local base="$out/$1"
    shift
    "$emu" stock --sensors --dvp --adc1 812 --paper-sensor present \
        --root "$root" --bootrom "$rom" --trace --flash "$flash" --timer3 \
        --te-ms 16.7 --scene "$scene" --key 8.3:SHUTTER:0.23 --key 12.5:PRINT:0.25 \
        --head-log "$base.head" --paper "$base.png" "$@" >"$base.log" 2>&1
    test "$(grep -c 'PD1000 print ' "$base.log")" -eq 1
    test "$(grep -c '^P ' "$base.head")" -eq 2
}
run_case complete --shot 27:"$out/live.png" --key 30:DOWN:0.32 \
    --shot 31:"$out/live-down.png" --seconds 32
grep 'print done lines 736 feed 80 strobes 47104' "$out/complete.log"
python3 "$(dirname "$0")/check_continuous.py" "$out/complete.head"
run_case hot --adc1-at 24.7:150 --key 28:PRINT:0.25 --shot 30:"$out/hot-fr.png" \
    --key 31:M:0.2 --shot 32:"$out/hot-en.png" --key 32.5:POWER:1 \
    --shot 34:"$out/hot-resume.png" --key 34.3:BACK:0.3 --shot 36:"$out/hot-back.png" --seconds 36.3
grep -E 'head got hot lines [1-9][0-9]* feed 0 ' "$out/hot.log"
cmp "$out/hot-en.png" "$out/hot-resume.png"
if cmp -s "$out/hot-en.png" "$out/hot-fr.png"; then exit 1; fi
run_case feed --paper-sensor out:26 --shot 29.5:"$out/feed-report.png" --seconds 30
grep -E 'paper ran out lines 736 feed ([1-9]|[1-7][0-9]) ' "$out/feed.log"

# Optional local emulator in which --adc1-at and out:T revert after 2 seconds.
# Always run the permanent-fault tests above on the unchanged emulator.
if [[ -n ${7:-} ]]; then
    emu=$7
    resume_case(){
        local base="$out/$1"
        shift
        "$emu" stock --sensors --dvp --adc1 812 --paper-sensor present \
            --root "$root" --bootrom "$rom" --trace --flash "$flash" --timer3 \
            --te-ms 16.7 --scene "$scene" --key 8.3:SHUTTER:0.23 --key 12.5:PRINT:0.25 \
            --head-log "$base.head" --paper "$base.png" "$@" >"$base.log" 2>&1
        test "$(grep -c 'PD1000 retry done' "$base.log")" -eq 1
        test "$(grep -c '^P ' "$base.head")" -eq 4
    }
    resume_case cooled --adc1-at 24.7:150 --key 26:PRINT:0.23 --shot 30.6:"$out/resume.png" \
        --key 31:PRINT:0.3 --seconds 34.3
    resume_case fed --paper-sensor out:26 --shot 32:"$out/feed.png" --key 32.5:PRINT:0.3 --seconds 35.2
    grep 'lines 0 feed .* strobes 0' "$out/fed.log"
    for job in cooled fed; do
        cmp "$out/complete.png" "$out/$job.png"
        cmp <(awk '/^S /{print $NF}' "$out/complete.head") <(awk '/^S /{print $NF}' "$out/$job.head")
    done
    resume_case roll --paper-sensor out:16 --shot 22:"$out/roll-alert.png" --key 23:PRINT:0.25 --seconds 39
    grep 'retry done skip 0 lines 736 feed 80 strobes 47104' "$out/roll.log"
fi
