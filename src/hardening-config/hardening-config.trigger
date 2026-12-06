#!/bin/sh
# FeralOS: a kernel cmdline fragment changed (any package) — reassemble
# /etc/kernel/cmdline and rebuild the installed UKI. Generic (watches
# /etc/kernel/cmdline.d). Install-time guarded: SetupBoot assembles itself.
# --write: the ATOMIC refresh lives in the tool (v0.2.0, issue #9) — an
# empty assembly is refused and the previous file survives; no shell
# redirect (it truncated the file and lost the installer marker).
[ -f /etc/kernel/cmdline.d/00-base.conf ] || exit 0
/usr/sbin/assemble-cmdline --write || exit 0
for m in /lib/modules/*; do
	[ -d "$m" ] || continue
	NEW_VERSION=${m##*/lib/modules/}
	k=$(ls /boot/vmlinuz-* 2>/dev/null | head -1)
	[ -n "$k" ] || continue
	FLAVOR=${k##*/vmlinuz-}
	FLAVOR=${FLAVOR%-$NEW_VERSION}
	FLAVOR=$FLAVOR NEW_VERSION=$NEW_VERSION /etc/kernel-hooks.d/50-booster.hook || true
done
exit 0
