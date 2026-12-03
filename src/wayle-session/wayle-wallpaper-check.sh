#!/bin/sh
# wayle-wallpaper-check — the harness verify probe for the wallpaper chain
# (issue feralos#16). Runs AS THE SESSION USER via `su - <user> -c` from
# the harness: the wayle D-Bus client must reach the USER session bus
# (/run/user/<uid>/bus) — a root-level check is refused by the bus.
# POSIX sh: the su login shell may be fish (skea999).
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
i=0
err="(never ran)"
until wayle wallpaper set /usr/share/wallpapers/feralos-default.png 2>&1 | grep -q "Wallpaper set"; do
    err=$(wayle wallpaper set /usr/share/wallpapers/feralos-default.png 2>&1 | tail -1)
    i=$((i + 1))
    [ "$i" -ge 120 ] && break
    sleep 2
done
[ "$i" -lt 120 ] && { echo "wallpaper OK"; exit 0; }
echo "wallpaper FAILED: $err"
exit 1
