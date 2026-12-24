#!/system/bin/sh

MODDIR=${0%/*}
[ "$MODDIR" = "$0" ] && MODDIR=.

sh "$MODDIR/scripts/etsshctl" status
printf '\n'
