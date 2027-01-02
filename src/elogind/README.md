# elogind (FeralOS override, 989 series)

Port of Alpine community/elogind **255.24** — FeralOS overrides the package
for two patches (0011 turnstile session resolution + 0012 unified power/logout):

## Turnstile session lookup → user display session

**Patch**: `0011-turnstile-session-resolve-to-display.patch`
(`src/login/logind-dbus.c`)

**Problem**: turnstile registers the shared per-user user-manager session
through its own PAM service (`/etc/pam.d/turnstiled` → `pam_elogind`). That
session has `Service=turnstiled`, `Class=background`,
`Type=unspecified` (no seat/TTY, no `XDG_SESSION_TYPE` in its PAM env). All
desktop processes that FeralOS runs in the user dinit (`niri`, `oo7-daemon`,
`key-rack`, portals, ...) live in that session (`cgroup /cN`).

`oo7-daemon` picks its prompter backend from the caller's session type
(`server/src/session.rs` → `Manager.GetSessionByPID(pid)` →
`Session.Type`): `wayland`/`x11` → GNOME backend
(`org.gnome.keyring.SystemPrompter` → `krytis-prompter`); anything else
(`unspecified`, `tty`) → CLI backend
(`org.freedesktop.secrets.CliPrompter`, only provided transiently by
`oo7-cli`, so GUI apps get `ServiceUnknown ... cliPrompter`).

**Fix** (inspired by Chimera Linux cports
`main/elogind/patches/turnstile-dbus-session.patch`, q66): when
`Manager.GetSessionByPID` resolves to a session whose `Service` is
`"turnstiled"`, return the user's display session (`user->display`) instead
when one exists. The helper `turnstile_session()` is the same as Chimera's
(`turnstile-dbus-session.patch` applies it to `Session.SetBrightness`; we
apply it to the D-Bus session lookup so all D-Bus clients — oo7 included —
resolve a turnstile-managed process to the real wayland/X11 login session).
No hardcoded session type: `user->display` is elected dynamically by logind,
so a graphical login started after the user manager is picked up
automatically; on a tty-only login the turnstiled session is returned
unchanged (CLI prompter, correct).

**Limitation**: libelogind's cgroup-based `sd_pid_get_session()` still
returns the turnstiled session (not D-Bus). polkit has its own turnstile
patch (`aports/src/polkit/patches/turnstile.patch`) that ignores the
`turnstiled` session and falls back to `sd_uid_get_display`.

## Files

- Alpine APKBUILD verbatim except: `_upstream=255.24` / `pkgver=989.$_upstream`
  (989 outranks Alpine), explicit `builddir`, and the extra patch in
  `source`/`sha512sums`.
- Alpine patches `0001`-`0010` and `elogind.initd` kept byte-identical.

## Update procedure (Alpine elogind bump)

1. Fetch Alpine `community/elogind/APKBUILD` for the new version.
2. Copy the new Alpine source list: replace patches `0001`-`00NN` and
   `elogind.initd` with Alpine's new/removed files (delete removed ones),
   verify `sha512sums` match Alpine's file.
3. Rebase `0011-turnstile-session-resolve-to-display.patch` on
   `src/login/logind-dbus.c`:
   - `method_get_session_by_pid()` must still resolve `session` before
     `session_bus_path(session)`;
   - the helper needs `Session->service`, `Session->user` and
     `User->display` (all in `logind-session.h`/`logind-user.h`, included
     transitively via `logind.h`).
4. Update `_upstream`, reset `pkgrel=0`, refresh the source and patch
   `sha512sums`.
5. Test: harness (selftest `turnstile_display_lookup`: `GetSessionByPID` of a
   user-dinit process must report the display session with `Type=wayland`)
   and live KeyRack/krytis prompt.

## Unified power + turnstile logout (ADR-026)

**Patch**: `0012-feralos-power-and-logout.patch`

- `elogind_run_helper()` executes `/usr/libexec/feralos-power <verb>`
  (poweroff/reboot/halt/kexec) as root instead of the configured
  `/sbin/{poweroff,reboot,halt}` busybox paths. The helper dispatches to
  dinit-shutdown on dinit and `/sbin/*` on OpenRC, so `loginctl
  poweroff/reboot/halt` works on both inits (no REBOOT→HALT race, no
  system-shutdown hook needed).
- `bus_session_method_terminate()` calls `user_stop(user, force=true)` when
  the target session's service is `turnstiled`, so standard
  `loginctl terminate-session` logs the user out (stops both the shared
  user-manager session and the display session).
