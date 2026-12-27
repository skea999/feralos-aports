# /etc/profile.d/feralos-xdg-data-dirs.sh — FeralOS per-user XDG_DATA_DIRS
# tails (flatpak user exports + nix profile). Shipped by niri-base-config
# (ADR-013: static config, no install-time variables).
#
# Sourced by /etc/profile — login shells AND the turnstile dinit backend
# (upstream backend/dinit sources /etc/profile before `exec dinit --user`),
# so the user-dinit session services started at login (pipewire, portals)
# inherit both paths. $HOME expands to the login user's home: /etc/environment
# stays home-free and the greeter only appends its own (nonexistent) home
# paths — no inotify EACCES and no cross-user leak.
# /etc/security/pam_env.conf stays BANNED (greeter pam_setcred ABORT, run
# 2026-12-25T00-30-11Z).
: "${XDG_DATA_DIRS:=/usr/local/share:/usr/share}"
case ":$XDG_DATA_DIRS:" in
  *":$HOME/.local/share/flatpak/exports/share:"*) ;;
  *) XDG_DATA_DIRS="$HOME/.local/share/flatpak/exports/share:$XDG_DATA_DIRS" ;;
esac
case ":$XDG_DATA_DIRS:" in
  *":$HOME/.nix-profile/share:"*) ;;
  *) XDG_DATA_DIRS="$HOME/.nix-profile/share:$XDG_DATA_DIRS" ;;
esac
export XDG_DATA_DIRS
