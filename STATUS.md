# STATUS

> **Update this file after EVERY completed step.** Latest entry on top.
> Plan: `PLAN.md`. Commit + push together with the step.

## Current

- **Step**: 9 — **desktop stack** **IN PROGRESS** — 9a/9b/9c/9d done (cli11 +
  quickshell + dms-shell + user dinit session stack landed). Next:
  niri-side integration checks.
- **Next action**: verify dms-shell against niri session (installer rules)
- **Desktop extras**: matugen 4.2.0 landed (DMS dynamic-theming backend,
  first Rust/cargo package); installer wiring (niri rules) + live VM
  validation pending.
- **Turnstile dual-init**: OpenRC service + boot-order fix (r6) — OpenRC niri session-stack validation pending.

## Log

### 2026-12-22 — the 3.25 verification round: 5 new/updated packages, all live-verified in the harness (164/164 on btrfs_standard_niriashell_full_nosbtpm)
- `liblowdown-4 3.1.1-r0` NEW — the `so:liblowdown.so.4` compat library (the last so.4 release): 3.25's nix 2.31.5-r3 needs it, lowdown-libs 3.2.1 ships so.5 (Alpine soname-bump gap). Ships ONLY the versioned shared object (no symlink/static/headers/man).
- `vector-config 0.1.0-r10` — back to the pure config (the r9 initd-experiment superseded); the logrotate takeover stays.
- `audit-dinit 0.1.0-r1` — the wrapper runs `auditd -n` (nofork), NOT `-f`: in audit 4.x `-f` = stderr+debug mode (no `/var/log/audit/audit.log` — log-notify's audit source dead) and a SIGHUP after a config change segfaults (NULL FILE* reopen). Live-verified on the target with debug_run.
- `desktop-settings 0.67.0-r0` — the latest upstream release (the 5-workspace layout: new veila-validate/stasis-validate bins, the pkexec helper `usr/libexec/desktop-settings-privileged`, the polkit action, the config yaml 640).
- `feralos-assistant 0.1.0-r0` — the vendored ursine = the **v0.50.0 TAG** (the commit snapshot f0d02fe was unstable = the verify-sources guard failed on both URLs); the shipped Cargo.lock's ursine-api entry aligned (0.49.0 → 0.50.0) for `--frozen`.
- `log-notify 0.2.13-r0` (upstream v0.2.13) — the daemon works even when a watched log and its directory do not exist yet.
- The 989 override series: `vector-openrc 989.0.62.0-r0` — the OpenRC initd + conf.d (the 0.55 verbatim), the takeover version rule (989 > any Alpine vector-openrc). Registered in docs/PACKAGES.md.

### 2026-10-14 — turnstile: OpenRC service + boot-order fix (dual-init)
- turnstile-openrc subpackage (r5): Alpine's turnstiled.initd + confd
  restored — same daemon, same dinit user backend (per-user dinit instances
  under OpenRC too). depend(): need elogind (not seatd).
- r6 boot-order fix: depend() += `before greetd` — greetd's login session
  must not open before turnstiled's control socket listens (pam_turnstile is
  optional/silent; live-caught on the OpenRC niri harness run: no user dinit
  spawned at boot; verified via debug_run: a greetd restart after the socket
  is up registers the session and spawns the user dinit).

### 2026-10-13 — matugen 4.2.0: DMS dynamic-theming backend (new package)
- NEW matugen 4.2.0 (GPL-2.0-or-later): Material You / base16 palette
  generator — the backend dms-shell runs for dynamic theming (wallpaper →
  palette → DankMatugen KColorScheme export consumed by the GTK/Qt/KDE
  theme sync). Absent from Alpine main/community/edge (wildcard search,
  2026-10); first Rust/cargo package in this repo.
- packaging (Alpine `bottom` pattern): cargo fetch --target="$CTARGET"
  --locked in prepare; cargo build --frozen --release; check() runs the
  upstream suite (6/6 green); installs target/release/matugen + LICENSE +
  CHANGELOG. Source = GitHub tag tarball v4.2.0 (sha512 f14ab0b5…).
- rehearsal (docker alpine:latest): abuild -F checksum → abuild -Fr green
  (fetch+build 1m53s, 4.8 MB signed apk); signature-verified local install
  (`apk add` without --allow-untrusted); `matugen --version` = 4.2.0.
  Harness notes: `apk update` before abuild -Fr (apk-tools 3 solves from
  cache only), pubkey into /etc/apk/keys before the index step.
- pending (installer repo): niri rules package list += matugen; live VM
  validation: DMS dynamic theme → KDE apps dark via the theme-sync plugin.

### 2026-09-30 — klogd-dinit: kernel ring → vector kern.log (Logging Round 1)
- NEW klogd-dinit 0.1.0-r0: system dinit service forwarding the kernel ring
  (`/sbin/klogd -n`, busybox) to /dev/log → vector routes facility kern to
  /var/log/kern.log; the wrapper also writes a one-shot /var/log/dmesg boot
  snapshot (early boot messages — /proc/kmsg replay starts at the oldest
  buffered record).
- Context: nothing forwarded the kernel ring before — rsyslog's imklog had
  no vector equivalent (vector has no kmsg source), so kern.log was orphaned
  (AppArmor denials, OOM, ACPI, hardware errors only on console/console log).
- dinit-only by design: the Alpine OpenRC klogd service `depend() need logger`
  (busybox syslogd), which FeralOS replaced with vector → not wired on OpenRC.
- Installed as a dinit core package (installer packages.go corePkgs) and
  enabled via defaultRunlevelsDinit (boot.d symlink).
- Rehearsal green: checksum-stable build, APK content checks, wrapper syntax,
  busybox klogd applet + /sbin/klogd present, dinit-check clean.

### 2026-09-30 — Artix-parity audit round (18 pkgs) + dead-code cleanup
- Full comparison of FeralOS dinit services vs Artix packages
  (gitea.artixlinux.org `packages/<name>-dinit`, base suite `artix/dinit-rc`).
- Fixes: seatd `-g seat -n 3` + `ready-notification = pipefd:3` + `before
  login.target`; nftables `stop-command` flush (`dinit-nftables stop`);
  iptables `-w 3`; sddm `+= depends-on elogind`; cosmic-greeter `+= depends-on
  seatd`; avahi/cupsd/dnsmasq `+= depends-on dbus`; turnstiled logfile →
  `/var/log/dinit/turnstiled.log` (Artix-style sed).
- `smooth-recovery = true` added where Artix has it: elogind, seatd, acpid,
  chronyd, cronie, rsync, earlyoom, dnsmasq, avahi, cupsd, firewalld, sshd,
  greetd, sddm.
- REMOVED dead packages `pipewire-dinit` + `wireplumber-dinit` (system
  services, never installed — Artix ships user-only; cosmic/kde/niri rules
  reference only the `-user-dinit` variants) + stale `_override/` strays
  (fuse-dinit, busybox-mdev-dinit).
- pkgrel +1 on all 18 touched packages; docker rehearsal green
  (checksum-stable builds, content checks, dinit-check clean).

### 2026-09-29 — 989 override series for Alpine-conflicting packages
- Conflict scan (`apk search -x` vs v3.24 main+community, plus edge/testing):
  `polkit` (community), `sd-tools` (community), `turnstile` (edge/testing) —
  exact same-name matches. No others (59 packages clean).
- New rule: conflicting packages use `pkgver=989.<upstream>` (dots only),
  `pkgrel=0`; `_upstream=` keeps the raw tag version for the source URL +
  builddir, so tarball names and sha512 are unchanged. The 989 major component
  always outranks any Alpine version field-by-field (apk numeric compare) — no
  client pinning, no repo-preference hacks.
- sd-tools: 0.99.990-r993 → 989.0.99.0-r0 (same patched tarball 0.99.0).
- turnstile: 0.1.11-r0 → 989.0.1.11-r0 (same tarball v0.1.11).
- polkit: 127-r0 → 989.127-r0 (same tarball 127 + turnstile.patch). Bonus fix:
  at equal pkgver the old r0 lost to Alpine's 127-r2, so the patch was never
  selected on a real system; now ours always wins.
- bump-upstream.sh made override-aware (`_upstream` field), sha512 fixed (was
  sha256 into sha512sums) + checksum-line matching fixed.
- CI client-test assertion updated to 989.0.99.0-r0; docs updated (PACKAGES,
  REPOSITORY, REPO-SETUP, README, GUIDE, PLAN).
- CI fix: polkit base vs polkit-elogind are mutually exclusive variants —
  build-job shared root now skips the elogind artifacts and client-test skips
  polkit-elogind-dinit (polkit packages had never passed CI before 989).

### 2026-09-27 — Step 9d: user dinit services (supervised session stack)
- NEW 6 packages, one service each (`/etc/dinit.d/user/`, Artix
  dinit-userservd model): dbus-user-dinit (dbus.user + scripts/dbus-session),
  pipewire-user-dinit, pipewire-pulse-user-dinit, wireplumber-user-dinit,
  wayland-wait-user-dinit (wait-wayland.user + scripts/wait-wayland),
  polkit-agent-user-dinit
- model: `.user` suffix, `load-options = sub-vars`, `smooth-recovery` /
  `restart = true`; dbus readiness via `ready-notification = pipefd:3` +
  launcher `dinitctl setenv DBUS_SESSION_BUS_ADDRESS` so every later user
  service inherits the bus address
- wait-wayland.user = compositor-agnostic gate: scripted, polls
  `$XDG_RUNTIME_DIR/wayland-*` (socket, 5 min budget) — nothing references
  a compositor by name (niri/KDE/cosmic/sway/... all work)
- polkit-agent pinned to distro-native polkit-gnome (glibc agents can't
  resolve elogind sessions — FIX-niri-dms.md round 23)
- dms-shell r1: depends += dbus-user-dinit + wayland-wait-user-dinit,
  ships dms.user (depends-on wait-wayland.user + dbus.user) +
  scripts/dms-session (resolves WAYLAND_DISPLAY from the socket)
- rehearsal (docker alpine:latest, one run): 6 pkgs abuild -Fr green;
  dms-shell needed quickshell resolution → real client flow (Pages repo +
  feralos.pub key) + `apk add --allow-untrusted` of the 2 fresh local deps;
  contents verified via tar -tf (all .user + scripts present, dms-shell:
  dms.user + dms-session + usr/bin/dms)
- CI green ×2 (6 pkgs; dms-shell r1) — multi-pass ordering handles
  wayland-wait-user-dinit (w > dms-shell alphabetically) via retry

### 2026-09-26 — Step 9c: dms-shell 1.6.2-r0 landed
- NEW dms-shell 1.6.2: Quickshell-based desktop shell (Material 3), musl
  native Go build — replaces nix dms-shell; depends accountsservice +
  quickshell (generic, NO compositor hard dep)
- sources: BOTH upstream tarballs — DMS v1.6.2 tag + dank-qml-common at
  pinned commit 26396ce4 (submodule, verified via `git ls-tree HEAD`);
  prepare() places it at repo root (name from .gitmodules) and runs
  `make sync-shell` (embeds QML into binary via shellembed, `-tags withshell`)
- build: go 1.26 (alpine:latest has 1.26.8 ≥ go.mod 1.26.5), Arch flags
  (-tags distro_binary,withshell -trimpath -buildmode=pie -mod=readonly
  -modcacherw, ldflags -s -w -linkmode=external -X main.Version=v1.6.2),
  GOTOOLCHAIN=local; dgop = embedded Go library (go.mod dep, NOT a runtime
  binary — no dgop package needed)
- packaging: `make install` with seds (Arch parity) — strip
  update-desktop-database / gtk-update-icon-cache, PLUS install-systemd
  ($HOME-based unit, Alpine has no systemd; Arch redirects it instead)
- contents: usr/bin/dms, 3 desktop entries, bash/zsh/fish completions
  (generated by running the built binary at package() time — root-safe
  allowlist), icon, LICENSE, README + docs/ (12 files); QML NOT shipped
  separately — embedded since v1.6 (share/quickshell/dms is pre-1.6 only)
- optdepends: cava + matugen DROPPED (absent on alpine:latest, verified via
  apk search; informational anyway); kept networkmanager, qt6-qtmultimedia,
  power-profiles-daemon, cups-pk-helper, i2c-tools, wtype
- rehearsal (docker alpine:latest, real client flow: keyring from Pages →
  local repo): abuild -Fr 43 s, `dms version` = v1.6.2, headless completion
  OK, embedded QML verified via strings, isolated-root smoke OK (134 pkgs)
- CI fixes (ordering, mechanical): build step now multi-pass — abuild
  re-indexes local repo after each success, deferred packages retried until
  graph exhausted (alphabetical ≠ topological: dms-shell → quickshell →
  cli11); shared-root smoke install now uses smoke-repositories file so
  local-pkg runtime deps resolve
- CI green: build + deploy + client-test (dms-shell installs from Pages,
  signature verified, deps resolve from same repo)

### 2026-09-26 — Step 9a/9b: cli11 2.7.2 + quickshell 0.3.1-r0 landed
- NEW cli11 2.7.2: quickshell build dep, absent in Alpine; builddir override
  (GitHub archive strips the `v` from the tag dir name)
- NEW quickshell 0.3.1-r0: QtQuick shell toolkit (DMS runtime dep); generic
  build (all compositor features ON), INSTALL_QML_PREFIX=lib/qt6/qml
- crash-handler DROPPED (cpptrace absent in Alpine) → `docs/DROPPED-FEATURES.md`
- Qt >= 6.9 needs private CMake components (Qt6QuickPrivate,
  Qt6WaylandClientPrivate) declared explicitly → makedepends gained
  qt6-qtdeclarative-private-dev + qt6-qtbase-private-dev (Alpine splits them
  out of the plain -dev packages)
- CI: Index moved BEFORE smoke; isolated smoke roots add our local indexed
  repos (repo ROOT dir — apk appends the arch itself, a /x86_64-suffixed
  entry doubles to x86_64/x86_64 and never resolves)
- Rehearsed in Docker before push: cli11 + quickshell build, contents check
  (usr/bin/quickshell + qs symlink + usr/lib/qt6/qml/Quickshell/*),
  quickshell --version, isolated-root smoke for both

### 2026-09-20 — r5 published: cmdline logfile patch + services log-type=file + dinit-boot-log
- dinit-chimera r5: init wrapper patch reads dinit_log_file from /proc/cmdline
  (booster does not forward unknown params to init env — live-verified:
  /proc/1/cmdline had no -l). Boots now produce /run/dinit-boot.log mirrored
  to /var/log/dinit/boot.log by dinit-boot-log.
- all type=process -dinit services: log-type=file -> /var/log/dinit/<name>.log
  (dinit default log-type=none discards stderr); pkgrel +1 on touched pkgs
- NEW dinit-boot-log 0.1.0-r1 (script + service + tmpfiles)
- Live-verified 47/47 harness verify; vector watches /var/log/dinit/*.

### 2026-09-19 — Alpine/Artix model: ship-only packages + dinitctl enablement
- Research: Artix dinit-rc optdepends (cryptsetup-dinit, lvm2-dinit,
  mdadm-dinit = SEPARATE optional packages), cronie-dinst ships service file
  only, alpm hook prints `dinitctl enable <service>` — admin enables. Source:
  artix/alpm-hooks dinit-hook + packages/cronie-dinit PKGBUILD
- All 41 -dinit packages: boot.d auto-enablement REMOVED (getty included);
  pkgrel → 2 (agent r3); enablement moved to installer rules
- Renames to Alpine initd names: chrony→chronyd (dep networking),
  smartmontools→smartd (--no-fork, was broken $cfgfile),
  openssh-server-common→sshd (REAL daemon + ssh-keygen -A, was empty
  internal placeholder), incus→incusd (dep networking), nix→nix-daemon,
  busybox-mdev→mdev, incus-feature-agent→incus-agent
- NEW networking-dinit: `networking` = scripted ifup -a (CRITICAL gap:
  nothing brought eth0 up under dinit; chimera network.target is only an
  ordering milestone). Network daemons now depends-on networking
- NEW incus-feature-dinit: incusd host daemon (was silently skipped; wrong
  service incus-feature-agent got auto-enabled instead)
- DELETE sshd-dinit: duplicate of openssh-server-common-dinit/sshd
- vector-dinit: depends-on vector-setup (ordering, mirrors OpenRC `before
  vector`), config path fixed vector.toml → vector.yaml (installer writes .yaml)
- generate-services.sh template: no boot.d; build.yml getty assertions
  updated (no more boot.d links in packages; chronyd/networking in key list)

### 2026-09-18 — sd-tools reinstated 0.99.990-r993: tmpfiles use-after-scope (#5)
- Boot test round 3: early chain OK (env/pseudofs/tmpfs/cgroups/modules via
  our GCC-built dinit-chimera + Alpine GCC dinit — both fine) until
  `early-tmpfiles-dev` → sd-tmpfiles SIGSEGV (139) → whole boot cascade FAILED
- Reproduced 100% in stock alpine:3.24.1 container: `sd-tmpfiles --create
  --boot` = 139; `--version` fine
- Upstream issue #5: CONF_PATHS_STRV compound literal has block-scoped
  lifetime; stored in config_dirs inside switch, used after switch →
  use-after-scope (ASan confirmed by issue author). clang keeps the dead slot
  → Chimera (clang) unaffected; GCC ≥14 reuses it → crash. sd-sysusers NOT
  affected (literal used inline as function arg = legal)
- Fix: static const array with CONF_PATHS_USR("tmpfiles.d") + cast — kills
  the UB for every compiler; keeps repo GCC-only (TOOLCHAIN.md)
- Version scheme: pkgver 0.99.990 (upstream tarball 0.99.0 via _upstream +
  builddir override) — beats any Alpine 0.99.x; revert to real version +
  drop patch when upstream fixes (#5); sd-sysusers NOT affected (literal
  used inline as function arg = legal)
  [superseded 2026-09-29 — now pkgver=989.0.99.0-r0, see top entry]
- CI: build job runtime-smokes `sd-tmpfiles --create --boot` (exit must be
  0/65/73, not 139/134); client-test asserts apk policy resolves 0.99.990-r993
  [now 989.0.99.0-r0 — assertion updated 2026-09-29]

### 2026-09-18 — boot test round 2: path fix CONFIRMED, empty-command stragglers
- Harness 2026-09-18T00-18-17Z: dinit PID1 loaded /lib/dinit.d/boot OK
  ('could not find service description' GONE) → relocation works
- New failure: `dinit: Could not load service incus-feature-agent: 'command'
  setting not specified.` → boot aborted (boot → error loading dependency)
- Cause: generated service had `type = process` + empty `command =` — dinit
  treats as fatal at LOAD time (boot fails entirely, not just that service)
- Sweep: only incus-feature-agent affected (grep `^command = *$` across src/)
- Fix: `command = /usr/sbin/incus-agent` (Alpine incus-agent.initd: binary
  runs foreground, openrc used command_background), pkgrel 1→2

### 2026-09-18 — CI smoke + generator + waits-for.d aligned to /lib (round 2)
- Round-1 CI run 35289343535 FAILED at smoke-install: workflow `build.yml`
  still asserted /usr/lib/dinit.d paths (masked by the same stale expectations
  the relocation removes) — assertions updated to /lib/dinit.d
- NEW catch: upstream `services/system` hardcodes ABSOLUTE
  `waits-for.d: /usr/lib/dinit.d/boot.d` — meson srvdir sed alone would leave
  `system` waiting on a nonexistent dir → ALL package boot.d services silently
  never started. prepare() now seds `services/system` too; build.yml asserts
  `grep waits-for.d: /lib/dinit.d/boot.d` on the installed file
- `scripts/generate-services.sh` template → /lib/dinit.d (future pkgs inherit)
- Living docs updated (PACKAGES/SERVICES/CONVERSION paths); historical log
  entries left as-is
- client-test `dinit-check -d /lib/dinit.d boot|system` aligned

### 2026-09-18 — services dir → /lib/dinit.d (boot failure root cause)
- First dinit boot test (installer run 2026-09-17T22-53-05Z) failed:
  `dinit: boot: could not find service description.` after booster switch_root
- Root cause: stock Alpine dinit 0.21 scans /etc/dinit.d, /run/dinit.d,
  /usr/local/lib/dinit.d, /lib/dinit.d — NOT /usr/lib/dinit.d
  (options-processing.cc build_paths; Chimera patches cports dinit, Alpine doesn't)
- Note: Step 2e CI smoke already source-verified this and used explicit
  `-d /usr/lib/dinit.d` — which MASKED the problem; PID 1 wrapper passes no -d
- Fix: dinit-chimera APKBUILD prepare() seds meson `srvdir` → '/lib/dinit.d'
  (meson `/` operator: absolute RHS discards prefix → EARLY_PATH etc coherent;
  tmpfdir /usr/lib/tmpfiles.d + dlibdir /usr/lib/dinit unaffected), pkgrel 1→2
- All 40 *-dinit APKBUILDs: install paths → /lib/dinit.d, pkgrel 0→1
  (boot.d relative links `../name` unaffected)
- Installer side synced: services.go symlinks → /lib/dinit.d,
  defaultRunlevelsDinit emptied (getty owned by getty-dinit pkg; plain-name
  link of a template is invalid — $1 not expanded),
  dinitReplacedByChimera skip-list (9 -openrc pkgs covered by chimera suite)

### 2026-09-17 — per-service smoke checks in CI
- Every file in /usr/lib/dinit.d/ syntax-checked with `sh -n` (targets + *.d
  dirs skipped); key services (boot, system, targets, dbus, sshd, chrony,
  cronie, acpid, irqbalance, earlyoom, vector, getty, getty@.service) must exist
- 1 fix cycle: key list said `chronyd`, package ships `chrony` — docker
  alpine:latest repro before push showed sole failure; commit 739ad09 green
  (build+deploy+client-test all success)

### 2026-09-15 — CI fixed after generator refactor (3 bugs)
- BUG 1: generator used sha256 but wrote into sha512sums → 38 stale hashes
- BUG 2: incus-dinit + incus-feature-agent-dinit conflict (both provide cmd:incusd)
  → per-apk isolated fresh-root smoke + shared-root skip of variant pair
- BUG 3: 9 services with empty command (one-shot/config services) + pipewire
  wrong binary → 7 type=internal + 3 real commands fixed
- All verified in docker alpine:latest before push (full rehearsal)
- Commit fc09675: all 3 jobs green

## Log

### 2026-09-15 — Step 6 COMPLETE (39 dinit packages, all 42 openrc covered)
- Generator script + 4 subpackage extractions + symlink fix
- 37 meaningful packages + 2 redundant (openssh-server-common → sshd-dinit,
  busybox-mdev → eudev). CI green (commits 07c1733, 535386e, 45ae0c9).

### 2026-09-15 — Step 4 COMPLETE (1 fix: dinit-check -d dir form)

## Log

### 2026-09-10 — Step 4 COMPLETE (2 fixes)
- `src/getty-dinit` + `getty@.service`/`getty` base installs correctly, boot.d symlinks validated, `dinit-check -d` passes
- 2 fixes: empty -doc subpackage removal, template `%I` → `$1` + base `getty` file (dinit-check load)

### 2026-09-10 — Step 2f ✅ COMPLETE — kdump tools in depends (r1 published, APKINDEX verified)

## Log

### 2026-09-10 — Step 2f COMPLETE
- depends += kexec-tools makedumpfile; pkgrel 0→1; all CI jobs green
- APKINDEX verified: V:0.99.24-r1, D: contains kexec-tools + makedumpfile
- early-kdump/try-kdump upstream services now tool-backed

### 2026-09-10 — Step 2e COMPLETE (1 fix: dinit-check -d dir form)
- depends += kexec-tools makedumpfile (verified on Alpine community);
  early-kdump/try-kdump upstream services become functional; pkgrel 0→1
- 2g bless-boot DEFERRED to LAST (user: not needed on our UKI stack, packaged
  for others) — section moved after Step 8 in PLAN.md

### 2026-09-10 — Step 2e COMPLETE (1 fix: dinit-check -d dir form)
- dinit-console hook: keyboard=loadkmap via /etc/conf.d/keymaps, full=+
  setfont via /etc/conf.d/consolefont; always exit 0; installed at
  /usr/libexec/dinit-console (upstream meson default, verified
  meson_options.txt — no build flag)
- Fix 1/2: smoke dinit-check needs `-d /usr/lib/dinit.d boot` (source-verified
  against dinit options-processing.cc; /usr/lib/dinit.d NOT in default dirs on
  non-usr-merged Alpine)
- client-test green: signature install + dinit-check boot+system

### 2026-09-10 — Step 2d COMPLETE — STEP 2 CLOSED
- client-test re-enabled + GREEN: fresh alpine, only feralos.pub, install
  dinit-chimera without --allow-untrusted, apk policy provenance, dinit-check
  boot+system PASS, sanity files/binaries OK
- dinit-check learnings: Alpine 0.21 renames it dinit-check (usr-merge);
  takes service NAME; drop-in dirs must exist → package now ships
  usr/lib/dinit.d/boot.d + etc/dinit.d/boot.d (needed by Step 6 *-dinit too)
- sysctl conf dropped from package: hardening sysctls are installer-owned
  (enableHardening toggle) — packaging would bypass the toggle
- Fixes: 2 distinct (dinit-check rename; service-name syntax) + 1 product fix
  (boot.d dirs) — all justified, zero rabbit holes

### 2026-09-10 — Step 2c COMPLETE (+ .gitignore trap fixed)
- dinit-cryptdisks hook: /etc/crypttab → cryptsetup open/close; key files,
  readonly/discard, already-open skip, graceful no-crypttab (CI exit 0 verified)
- upstream cryptdisks.sh confirmed pass-through contract + [-x] graceful guard
- 🔴 TRAP: skeleton .gitignore had `src/` → git add silently dropped the hook
  (CI sha512sums mismatch). Refined to src/*/src/ + src/*/pkg/. Fix 1/2 used.
- btrfsStandardServer (crypttab swap) now covered by the package

### 2026-09-10 — repo reorganized: packages under src/ (URL normalized)
- `dinit-chimera/` → `src/dinit-chimera/` (git mv, history preserved)
- NEW RULE: `src/` contains ONLY package dirs — one dir per package, all its
  assets inside (hooks, sysctl, service files); root stays clean
- workflow glob `src/*/APKBUILD`; docs synced (PACKAGES/REPOSITORY/CI/README/PLAN)
- terminology fixed: "stable contract (mandatory)" (was "upstream contract")
- **Pages URL: REPODEST follows the package parent dir → src/ changed it**;
  FIXED via Collect-step normalization (site/src → site/feralos-aports):
  documented URL `.../feralos-aports/x86_64/` is stable against future layout
  changes; client-test hardcode still matches (re-enable at 2d)

### 2026-09-10 — Step 2b COMPLETE (zero fixes)
- dinit-devd hook (eudev: /sbin/udevd, /bin/udevadm) installed at
  /usr/libexec/dinit-devd — upstream default meson path, no build flag needed
- sha512 pinned; CI smoke: installed + sh -n + settle executed live
- Run 34900455477: build/deploy success, client-test skipped (by design)
- Blocking gap CLOSED: with 2c+2d the suite becomes boot-functional

### 2026-09-10 — policy update: NO skipped gaps (user request) — new Steps 2e/2f/2g
- Console hook no longer skipped → **2e**: kbd loadkmap/setfont via /etc/conf.d/keymaps+consolefont (kbd-bkeymaps + font-terminus already in standardPackages)
- kdump → **2f**: kexec-tools 2.0.32 + makedumpfile 1.7.9 VERIFIED on Alpine community → add to dinit-chimera depends (early-kdump/try-kdump become functional)
- bless-boot → **2g**: NOT on Alpine (404 main+community) → package systemd-bless-boot standalone from systemd source; INERT on our UKI stack (no systemd-boot A/B) — ships ready for future; fallback DROPPED-FEATURES if build infeasible
- Device monitor: dummy stays (upstream default), real monitor = backlog
- PACKAGES.md divergence table updated; BOOT.md console row updated

### 2026-09-10 — Step 2a COMPLETE
- dinit-chimera-0.99.24-r0.apk: CI build green (meson direct — abuild-meson
  conflicts with -Dsbindir), smoke-install checks passed (boot service, mnt
  helper, init wrapper at /usr/libexec/dinit/init targeting /usr/bin/dinit,
  no bin-dir init leak)
- KEY FIX: -Dsbindir=bin — upstream hardcodes dinit_path=$prefix/sbindir/dinit,
  Alpine ships /usr/bin/dinit; wrapper relocation moved /usr/bin/init (sbindir=bin)
  instead of /usr/sbin/init
- Pages: feralos-aports/feralos-aports/x86_64/{dinit-chimera-0.99.24-r0.apk, APKINDEX.tar.gz} → 200
- Fix budget: 1/2 used

### 2026-09-10 — RULE 0 added + sd-tools dropped
- New rule 0: USE Alpine packages whenever they exist (checked on target branch
  v3.24 main+community); build ours only for missing/patched packages
- Verified: sd-tools 0.99.0-r3 in Alpine v3.24/community AND edge/community,
  provides cmd:sd-tmpfiles + cmd:sd-sysusers → our APKBUILD REMOVED from active
  tree (git history keeps it); Steps 1a/1b marked DONE-SUPERSEDED (kept as
  pipeline proof)
- client-test job disabled (`if: false`) until dinit-chimera lands (2a)
- docs/REPO-SETUP.md added: client setup on Alpine (key, repositories, real
  Pages URL layout, verification, origin policy, troubleshooting)
- PACKAGES.md: sd-tools section superseded; Alpine as-is table updated

### 2026-09-10 — Steps 1a + 1b COMPLETE
- `sd-tools-0.99.0-r0`: CI build (meson, acl=enabled, tests OK) + smoke-install
  verified (sd-tmpfiles, sd-sysusers present)
- **1b client-test GREEN**: fresh alpine:latest trusts ONLY feralos.pub →
  `apk add sd-tools=0.99.0-r0` from Pages WITHOUT --allow-untrusted → installed;
  provenance via apk policy. Signature chain cryptographically closed.
- Fixes (all distinct, within limits): no curl in alpine container (busybox
  wget); repo URL = repo ROOT (apk appends arch itself, /x86_64 doubled it);
  **version PIN =0.99.0-r0 required** — see next entry
- ⚠️ **Correction**: Alpine community HAS sd-tools 0.99.0-r3 (v3.23+; earlier
  "testing 404" was the wrong repo). We KEEP ours: self-contained repo + our-key
  signing. Client/installer MUST pin `=0.99.0-r0` (or our repo must be preferred)
  else apk resolves the newer Alpine package and bypasses our signature.
- Workflow: client-test job added (build → deploy → client-test chain)

### 2026-09-10 — DROPPED-FEATURES.md registry added

### 2026-09-14 — Step 1a DONE: CI green, Pages serving repo
- run 34789690767: build success + deploy success (6 attempts, see fixes below)
- sha512 sd-tools 0.99.0: f82471a33f204766977c24a56c78ad41a295cb7b7c8190bdad4d40c45db67677c3bb2f71222fc02ca1c42653bc60b2cf742b0114b5bfc2d9efdfc238c866c52f
- fixes landed: pub key derived via openssl (abuild-sign -e requires .pub),
  sha512sums entry needs "hash␣␣filename" format, abuild -Fr (autoinstall deps),
  `apk update` before abuild (apk-tools 3 resolves from cache only),
  checkdepends="bash" (test-sysusers.sh shebang → exit 127)
- test-sysusers 2/2 note: tmpfiles OK; sysusers OK after bash
- repo URL on Pages: https://skea999.github.io/feralos-aports/feralos-aports/x86_64/
  (REPODEST dir = source repo name, NOT v3.24/main — update installer docs/usage)
- APKINDEX.tar.gz + sd-tools-0.99.0-r0.apk both HTTP 200

### 2026-09-10 — DROPPED-FEATURES.md registry added
- Any dropped feature (rule 6) now requires an entry in docs/DROPPED-FEATURES.md:
  feature, reason, re-enable command, retry condition
- Registry pre-populated with policy-enabled features (sd-tools acl, tests)

### 2026-09-10 — rules clarified: optional pkgs mandatory, features best-effort, mkinitfs untested
- RULE 5 split: optional PACKAGES all mandatory (acl-dev etc. in makedepends);
  optional FEATURES best-effort — droppable only if build breaks AND boot
  doesn't need them (drop documented in STATUS)
- RULE 7 (ex-6) reworded: mkinitfs NOT tested by us — packages stay neutral,
  verified facts documented (Step 5 notes) for anyone picking it up
- Step 5 DoD back to booster-only boot; mkinitfs moved to a documentation
  subsection (init= support, idempotent handoff, cryptsetup feature note)
- PACKAGES.md sd-tools comment updated

### 2026-09-10 — policy: all optional features ON + mkinitfs compat in plan
- RULE 5 added: all optional deps/features ENABLED (sd-tools `-Dacl=enabled`,
  feature option — previous `-Dacl=true` was wrong syntax)
- RULE 6 added: packages initramfs-agnostic (no booster-specific deps)
- Step 5 extended: boot test with BOTH generators — mkinitfs `init=` support
  SOURCE-VERIFIED (`initramfs-init.in`: myopts init/init_args, exec switch_root
  "$KOPT_init", recovery shell if missing); pseudo-fs handoff idempotent;
  mkinitfs needs `cryptsetup` feature in conf for LUKS parity
- PLAN.md: Progress-at-a-glance table; Steps 0 + 3a marked DONE with evidence

### 2026-09-10 — Steps 1/2 split after upstream fact-finding
- Step 1 → **1a** (build) + **1b** (client-side signature test, closes old 3b)
- Step 2 → **2a** (build + init relocation) / **2b** (dinit-devd) / **2c**
  (dinit-cryptdisks) / **2d** (sysctl + final)
- Facts resolved (all upstream-verified):
  - sd-tools: only tag v0.99.0; C/gnu11; deps libcap (required) + libacl
    (option); NOT packaged on Alpine (testing 404)
  - dinit-chimera: init wrapper installed by meson to **/usr/sbin/init**
    (early/scripts/meson.build) → package() relocates to
    /usr/libexec/dinit/init (openrc coexistence)
  - NO scdoc needed (single pre-rendered manpage early-modules.target.8)
  - eudev paths: udevd = /sbin/udevd, udevadm = /bin/udevadm
    (eudev APKBUILD: --sbindir=/sbin --bindir=/bin; Alpine NOT usr-merged)
- PACKAGES.md drafts updated with resolved facts (no open TODOs left on 1a/2a)

### 2026-09-10 — Step 3a COMPLETE
- Secrets `ABUILD_PRIVKEY` + `ABUILD_KEYNAME=feralos` set as Repository secrets
  (were initially in github-pages environment → build job couldn't see them)
- Smoke test bug fixed: abuild-sign embeds signature into the file, temp removed
  — old `ls .SIGN*` assertion could never pass; new check = signed file differs
- Run `054869f` success with real key; run `90968af` (docs/CI.md) success
- `feralos.pub` on Pages MATCHES `~/.abuild/feralos.rsa.pub` (diff verified)
- Docs: `docs/CI.md` — pipeline, secrets, GitHub management, rotation

### 2026-09-10 — reordered: Step 3a (signing) pulled before Step 1
- Rationale: validate risky infra (secrets/keys/Pages) early; Step 1 then lands
  directly into a working publish pipeline
- PLAN.md: Step 3 split into 3a (now) + 3b (end-to-end with sd-tools)
- Workflow: added abuild-sign smoke test

### 2026-09-10 — Step 0 COMPLETE
- Run #3 (`fcc6be0`): build ✅ deploy ✅ — repo skeleton verified end-to-end
- Pages live: https://skea999.github.io/feralos-aports/ (placeholder README.txt;
  404 on root = no index.html, harmless for apk)
- DoD met: workflow exists, pushes clean, CI green

### 2026-09-10 — CI fix: empty-repo robustness
- First CI run failed as expected (no APKBUILDs yet): `*/APKBUILD` glob stayed
  literal → `cd *` error. Fixed with POSIX guard (`[ -e "$d" ] || continue`),
  "skipped" message on empty repo, signing-key fallback (`abuild-keygen -a -n`
  until secrets land in Step 3), Collect-site guard for empty ~/packages

### 2026-09-10 — repo bootstrapped
- Documentation moved in from installer repo, split by competence
  (packaging docs here; system docs BOOT/TROUBLESHOOTING stay in installer
  `docs/dinit/`)
- PLAN.md created (8 steps, checkbox-driven)
- No APKBUILDs yet — Step 0 not complete

## Blockers

- none
