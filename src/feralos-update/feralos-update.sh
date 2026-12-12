#!/bin/sh
# FeralOS system update — wired to the DMS System Update button
# (updaterCustomCommand) and usable manually: feralos-update
# Sequence: apk -> flatpak (if installed) -> nix (if installed).
# Best-effort: a failing phase bumps the error counter, later phases still
# run; exit code = error count. Privileged steps use sudo (prompt in this
# terminal — DMS opens one with the update banner).
#
# --count: print ONLY the number of upgradable APK packages (fast — local
# indexes, no network) and exit. This feeds the ashell Updates module
# (check_cmd = "feralos-update --count", the ashell-config flagship bar);
# each line of `apk version -l '<'` = one upgradable comparison.
if [ "${1:-}" = "--count" ]; then
    apk version -l '<' | grep -c ' < '
    exit 0
fi

echo "=== FeralOS update ==="
errors=0
run() {
    echo
    echo "--- $1 ---"
    shift
    "$@" || { echo "!!! FAILED: $*"; errors=$((errors + 1)); }
}

# --- 1. APK (always) ---
run "APK: refresh indexes" sudo apk update
run "APK: upgrade system" sudo apk upgrade --available

# --- 2. Flatpak (if installed) ---
if command -v flatpak >/dev/null 2>&1; then
    echo
    echo "=== Flatpak ==="
    run "Flatpak: remove unused (user)" flatpak uninstall --unused -y
    run "Flatpak: remove unused (system)" sudo flatpak uninstall --unused --system -y
    run "Flatpak: update (user)" flatpak update --user -y
    run "Flatpak: update (system)" sudo flatpak update --system -y
else
    echo
    echo "=== Flatpak not installed - skipping ==="
fi

# --- 3. Nix (if installed) ---
if command -v nix >/dev/null 2>&1; then
    echo
    echo "=== Nix ==="
    run "Nix: refresh channels" nix-channel --update
    run "Nix: upgrade profile packages" nix profile upgrade '.*'
    run "Nix: trim generations (keep last 5)" nix-env --delete-generations +5
    run "Nix: garbage collect" nix-collect-garbage
    if [ "$(id -u)" != 0 ] && sudo test -e /root/.local/state/nix/profiles/profile; then
        echo
        echo "=== Nix (root profile) ==="
        run "Nix: trim root generations (keep last 5)" sudo nix-env --delete-generations +5
        run "Nix: garbage collect (root)" sudo nix-collect-garbage
    fi
else
    echo
    echo "=== Nix not installed - skipping ==="
fi

echo
if [ "$errors" -eq 0 ]; then
    echo "=== Update completed with no errors ==="
else
    echo "=== Update completed with $errors error(s) ==="
fi
exit "$errors"

