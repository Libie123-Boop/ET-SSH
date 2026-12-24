#!/system/bin/sh

MODDIR=${0%/*}
[ "$MODDIR" = "$0" ] && MODDIR=.

(
    i=0
    while [ "$i" -lt 180 ]; do
        if [ "$(getprop sys.boot_completed 2>/dev/null)" = "1" ]; then
            break
        fi
        sleep 1
        i=$((i+1))
    done
    sh "$MODDIR/scripts/etsshctl" start >/dev/null 2>&1
) &
