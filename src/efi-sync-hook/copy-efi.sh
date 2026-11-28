#!/bin/sh
# efi-sync-hook — APK post-commit hook (dual-disk layouts): mirror /boot/efi
# to /boot/efi2 after a kernel-package commit. SELF-GUARDING: single-disk
# systems (no /boot/efi2) no-op silently — one package serves every layout.
# GENERIC: matches any linux-* kernel commit in the latest apk log.
# NOTE: replaces the installer-written copy-efi.sh whose
# `grep -qE ... | grep -q` pipeline could NEVER match (two quiet greps —
# the second got no input, so the rsync was dead code). Package content +
# bug fixed (user decision 2026-11-28: no installer-written hooks).
[ -d /boot/efi2 ] || exit 0
[ "${STAGE}" = "post-commit" ] || exit 0
case "${APK_COMMAND}" in
    upgrade | add | fix) ;;
    *) exit 0 ;;
esac
latestLog=$(ls -t /var/log/apk/* 2>/dev/null | head -n 1)
[ -n "${latestLog}" ] && [ -f "${latestLog}" ] || exit 0
if grep -qE "linux-" "${latestLog}" 2>/dev/null; then
    echo "efi-sync-hook: kernel commit detected — rsync /boot/efi -> /boot/efi2"
    rsync -a --delete /boot/efi/ /boot/efi2/
fi
exit 0
