#!/bin/sh
# FeralOS: elogind execs the absolute /sbin/poweroff (busybox, SIGUSR2 —
# ignored by dinit) AFTER these hooks. Trigger the real dinit shutdown here.
case "$1" in
poweroff) exec /usr/sbin/dinit-poweroff ;;
reboot)   exec /usr/sbin/dinit-reboot ;;
halt)     exec /usr/sbin/dinit-halt ;;
esac
