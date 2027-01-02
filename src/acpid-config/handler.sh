#!/bin/sh
# FeralOS ACPI handler (acpid-config, replaces Alpine /etc/acpi/handler.sh).
# Single ACPI/button owner on every install (headless + desktop, OpenRC +
# dinit): elogind is configured to ignore system buttons/lid (elogind-config).
# Power always calls the absolute central wrapper (root -> feralos-power
# init-aware helper), never a PATH-dependent busybox applet.
PATH="/usr/share/acpid:/usr/sbin:/usr/bin:/sbin:/bin"
log() { logger -t acpid "$*"; }

case "$1:$2:$3:$4" in
button/power:PWRF:* | button/power:PBTN:*)
	log 'Power button pressed'
	exec /usr/bin/poweroff
	;;
button/sleep:SLPB:*)
	log 'Sleep button pressed'
	exec /usr/libexec/feralos-power suspend
	;;
button/lid:*:close:*)
	log 'Lid closed'
	# Suspend on lid close unless on AC (Alpine default behaviour).
	power-supply-ac || exec /usr/libexec/feralos-power suspend
	;;
esac

exit 0
