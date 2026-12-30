#!/bin/sh
# Re-apply the CAP_NET_BIND_SERVICE file capability on /usr/bin/dnscrypt-proxy:
# an Alpine dnscrypt-proxy apk upgrade REPLACES the binary and file
# capabilities do not survive the replacement. Fires whenever anything changes
# under /usr/bin (the trigger path in the APKBUILD); setcap = idempotent, so
# the broad path = harmless — same mechanism as oo7-server-user-dinit.
setcap cap_net_bind_service=+ep /usr/bin/dnscrypt-proxy
