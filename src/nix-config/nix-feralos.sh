# FeralOS nix env (nix-config) — sh/bash/profile.d.
# XKB_CONFIG_ROOT: nix-installed GUI apps need the host X11 xkb data
# (their own /nix/store copy is incomplete; the host file wins).
# OWN FILE: no append to Alpine's nix-daemon.sh (vendor, drift-prone) —
# profile.d sources every file, so a separate name carries our exports.
export XKB_CONFIG_ROOT=/usr/share/X11/xkb
