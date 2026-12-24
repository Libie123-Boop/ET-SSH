#!/system/bin/sh

MODDIR=${0%/*}
[ "$MODDIR" = "$0" ] && MODDIR=.

if [ -f "$MODDIR/scripts/etsshctl" ]; then
    sh "$MODDIR/scripts/etsshctl" stop >/dev/null 2>&1
fi
rm -rf /data/adb/etssh
