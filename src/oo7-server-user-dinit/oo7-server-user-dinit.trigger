#!/bin/sh
# Re-apply the CAP_IPC_LOCK file capability on /usr/libexec/oo7-daemon: an
# oo7-server apk upgrade REPLACES the binary and file capabilities do not
# survive the replacement. Fires whenever anything changes under /usr/libexec
# (the trigger path in the APKBUILD); setcap = idempotent, so the broad
# path = harmless. The capability = the first layer of the oo7 mlock story
# (the memlock rlimit entries = the second, users.go setupLimits); see the
# post-install script for the full WHY.
setcap cap_ipc_lock=+ep /usr/libexec/oo7-daemon
