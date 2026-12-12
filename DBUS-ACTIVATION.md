# D-Bus activation pattern (ADR-010)

FeralOS rule: every D-Bus-activatable daemon is a dinit service; D-Bus
activation is only a trigger that starts that unit. This repository ships the
mechanism (the `feralos-dbus-activate` shim + materializers) and every
override. Upstream package files are never modified.

FeralOS-repo counterparts: `docs/architecture/dbus-activation.md` (mechanism,
inventory, checklist) and `docs/architecture/boot-oneshots.md` (oneshot
pattern); decision record: ADR-010 in the feralos repository.

## The launch-helper gate (why /etc does not work)

The system bus activates through the setuid `dbus-daemon-launch-helper`. Its
config parser is the "trivial" one: it resolves service names ONLY against the
standard system service directories, in order:

1. `/usr/local/share/dbus-1/system-services`
2. `/usr/share/dbus-1/system-services`
3. `<datadir>/dbus-1/system-services` (usually `/usr/share`)
4. `/lib/dbus-1/system-services`

`/etc/dbus-1/system-services` and `/run/dbus-1/system-services` are loaded by
the daemon itself (they appear in `ListActivatableNames`) but are NEVER
searched by the helper — activation raw-spawns the `/usr/share` twin or fails
with `Spawn.ServiceNotFound` (live-verified on dbus 1.16.2).

abuild forbids packaging under `/usr/local`, so:

- system overrides ship in `/usr/share/dinit/dbus-system-services/` and the
  `dbus-services-setup` oneshot (both inits, ordered before dbus) copies them
  into `/usr/local/share/dbus-1/system-services` at boot;
- session overrides ship in `/usr/share/dinit/dbus-services/` and are
  materialized at login into `$XDG_RUNTIME_DIR/dbus-1/services` (no helper on
  the session bus — every servicedir is eligible).

## Adding a new activatable service

1. dinit unit `/lib/dinit.d/<Name>` — canonical bus name; wrapper+config
   pattern (ADR-008) for configurable daemons; `depends-on = dbus`.
2. Override `<Name>.service`:

   ```ini
   [D-BUS Service]
   Name=<Name>
   Exec=/usr/libexec/dinit/dbus-activate <Name> -- <upstream exec>
   User=root
   ```

   (`User=` is required by the helper.) Installed to
   `/usr/share/dinit/dbus-system-services/` (system) or
   `/usr/share/dinit/dbus-services/` (session) — NEVER
   `/etc/dbus-1/system-services`.
3. Aliases: separate `<Alias>.service` files with the same Exec target unit.
4. APKBUILD: `depends="feralos-dbus-activate"`, pkgrel bump, sha512sums
   (recompute; a sum bump must land in the SAME commit as its source files).
5. feralos repo: package list + `dinitServices` (only when the unit name
   differs from the OpenRC script name) + docs (inventory in
   `docs/architecture/dbus-activation.md`).
6. CI (build+deploy+client-test) → GitHub Pages. Verify the APKINDEX before
   harness runs (deploy race).

## Flatpak-sourced activation targets (the `-flatpak-user-dinit` companions)

A flatpak app cannot ship an apk, so WE write the companion: package name =
`<full-reversed-DNS-app-ID-normalized>-flatpak-user-dinit` (full DNS normalized
for apk — lowercase, `.`→`-`, `_`→`-`; the `-flatpak-` infix marks the source;
see `docs/architecture/dbus-companions.md` in the feralos repo for the full
convention, the derivation the audit performs, and the unit shapes). The
activation files themselves live in the app's exports
(`/var/lib/flatpak/exports/share/dbus-1/services`) — we never touch them; our
override (same dir as the apk companions) shadows them at session start. The
Exec in the unit = VERBATIM from the stable-branch export (`flatpak run
--branch=stable …` — app-id/branch references, upgrade-safe). Shipped
(`c5757ec`): `org-gnome-epiphany` (SearchProvider + WebAppProvider),
`org-gnome-snapshot`, `app-drey-keyrack`, `com-github-tchx84-flatseal`. APKBUILD
template: `dconf-user-dinit`; `depends="dinit flatpak feralos-dbus-activate"`.

The audit (`skea999/feralos-dbus-audit` ≥ 0.1.4) derives the companion name
from the app ID in the Exec and apk-adds the package at install time — a target
without a shipped companion = GAP, exit 1 (fail loud, by design).

## Nix-sourced activation targets (the `-nix-user-dinit` companions — designed, not yet needed)

Same companion pattern, ONE structural difference: the nix Execs are
generation-pinned store paths (`/nix/store/<hash>/…`) — a unit can NEVER embed
them. The companion unit's command is therefore the standalone resolver
`feralos-dbus-nix-resolve <bus>` (Go repo, the audit CI pattern; reads the
CURRENT profile `.service` at every start and execs the vendor command —
upgrade/GC-safe, fails loud when the app is gone), shipped by the
`feralos-dbus-nix-resolve` aports package and listed in every
`*-nix-user-dinit` `depends=`. Package name =
`<full-reversed-DNS-app-ID-normalized>-nix-user-dinit` (chosen per app); one
package per nix app, N units inside; overrides shim-routed as usual; the
per-app package declares VERSIONED provides of every bus name in the
`<bus>-nix-user-dinit` form — that provide IS the audit's resolution
candidate (a nix `.service` carries no app identity; UNVERSIONED provides are
virtual and `apk add` refuses them). No `nix` CLI anywhere —
the audit detects the nix targets by scanning the profile servicedirs directly
(`/nix/var/nix/profiles/profile/…` + `/home/*/.nix-profile/…`, exists-or-skip,
scanned LAST — flatpak exports and `/usr/share` win a dual-source bus name,
mirroring `XDG_DATA_DIRS`). No generation, no exemptions: a nix target without
a companion = GAP, exit 1, the candidate name names the package to ship.

TODAY: zero companions to ship (no dbus-activatable nix app in any fixture).
The full convention, unit template and step-by-step runbook live in
`docs/architecture/dbus-companions.md` (feralos repo) — follow it mechanically
when the first nix app lands in the rules.

## Boot-time oneshot pattern (reference: `dbus-services-setup`)

Shipped by `feralos-dbus-activate` — copy this shape for any boot task that
must run before a consumer on BOTH inits:

- script `/usr/libexec/dinit/<name>-setup`: POSIX sh, busybox-safe,
  idempotent, self-healing, `exit 0` no-op, loud non-zero failure
  (reference: `src/feralos-dbus-activate/dbus-system-services-setup`)
- dinit unit `/lib/dinit.d/<name>`: `type = scripted` /
  `command = /usr/libexec/dinit/<name>-setup` / `before = <consumer>` /
  `depends-on = <consumer's dep, e.g. local.target>` / `restart = false`
  (reference: `src/feralos-dbus-activate/dbus-services-setup`)
- OpenRC initd `/etc/init.d/<name>`: `openrc-run`,
  `depend() { before <consumer> }`,
  `start() { ebegin ...; /usr/libexec/dinit/<name>-setup; eend $?; }`
  (reference: `src/feralos-dbus-activate/dbus-services-setup.initd`)
- SAME name on both inits; enabled from the feralos installer via
  `defaultRunlevels.boot` (rc-update always + dinit boot.d).

## Verifying on a target

- `dinitctl --system list | grep <unit>` / `rc-status --all`
- `dbus-send --system --print-reply --dest=org.freedesktop.DBus / org.freedesktop.DBus.ListActivatableNames`
  — enumerated does not mean activatable
- trigger activation, then check the dinit started marker AND that the daemon
  environ has no `DBUS_STARTER_*` (raw helper spawns carry them; the shim
  excludes them): `tr '\0' '\n' < /proc/<pid>/environ | grep DBUS_STARTER_`
- the feralos harness enforces all of this: `dbus_activation_uniform` +
  `dbus_activation_env`
