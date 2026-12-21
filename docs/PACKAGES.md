# Dinit Packages (FeralOS aports)

> Sources verified 2026-09-10. APKBUILD drafts mirror Chimera's own cports template
> (`main/dinit-chimera/template.py`) translated to Alpine abuild.

## Repo Layout (nested in skeaAlpineInstaller, own .git + tags)

```
feralos-aports/
├── src/                               # ALL packages — one dir per package
│   ├── dinit-chimera/
│   │   ├── APKBUILD
│   │   ├── dinit-devd                 # [FeralOS] eudev hook (stable contract, mandatory)
│   │   ├── dinit-cryptdisks           # [FeralOS] crypttab hook
│   │   └── sysctl/10-feralos.conf     # hardening sysctls (port from hardening feature)
│   ├── getty-dinit/                   # Step 4
│   ├── turnstile/ · polkit/           # Step 7
│   └── *-dinit/                       # Step 6 (dbus, sshd, …)
├── feralos.pub                        # public key (repo signing)
├── .github/workflows/build.yml        # CI: build src/*/APKBUILD → index → pages
└── docs/                              # this documentation
```

## Alpine Packages Used As-Is (rule 0 — prefer Alpine, always)

| Package | Repo | Role |
|---------|------|------|
| `dinit` 0.21.0 | community | PID 1, `dinitctl`; `dinit-shutdown/halt/reboot/soft-reboot/poweroff` (built `--shutdown-prefix=dinit-`) |
| **`sd-tools` 0.99.0-r3** | **community (v3.24 + edge)** | `sd-tmpfiles` + `sd-sysusers` — Alpine's build is broken at runtime (upstream #5), so FeralOS overrides it with `989.0.99.0-r0` (below) |
| `snooze` 0.6 | community | timer for `tmpfiles-clean` service |
| `eudev` | main | udevd (`/sbin/udevd`) + udevadm (drives `dinit-devd` hook) |
| `kmod` | main | libkmod for compiled helpers |
| `util-linux` | main | mount(8) `-a` semantics, fsck, sulogin (verify provider) |
| `tzdata` | main | tzdb |
| `meson`, `kmod-dev`, `linux-headers` | main | makedepends |

## Source & stability policy (ALL packages)

1. **Tags only.** Source = upstream **release tag tarball**
   (`.../archive/refs/tags/v<pkgver>.tar.gz`). `pkgver` MUST equal the upstream
   tag (**exception**: packages sharing a name with an Alpine package use the
   `989.<upstream>` override series — see below). **Never** master/main/HEAD/commit snapshots.
2. **Why**: tags are immutable, checksummable, upstream-tested snapshots. These
   repos have NO "stable" branches — `master` moves daily; the tag series IS
   the stable channel (Chimera itself pins tags in its own distro the same way).
3. **Checksum mandatory** — `sha512sums` verified by abuild + CI; missing or
   `SKIP` hash = build failure. Integrity is pinned per package.
4. **Bump procedure**: check the upstream tags page → new tag exists → bump
   `pkgver` (or `_upstream` for override-series packages; reset `pkgrel=0`) →
   recompute sha512 → CI green → push.
5. **Rule 0 first**: if Alpine already packages it, use Alpine's — their pinned
   source is maintained for us. **Exception**: if the Alpine build is broken at
   runtime (`sd-tools`) or we need FeralOS patches (`polkit`), we override with
   the 989 series so apk always selects our build.
6. **No-tag upstreams**: if a project ships no tags, the package is BLOCKED —
   register it in `STATUS.md`; do not invent versions from commits.

### Override series (Alpine name conflicts)

If a FeralOS package has the **same name** as an Alpine package, `pkgver` is
`989.<upstream-version>` (dots only, raw upstream version in `_upstream=`;
`pkgrel` normal, 0 for a first rebuild). apk compares version fields
numerically, left to right: the `989` major component always outranks any
Alpine version forever, so our build is always selected while source URLs and
sha512 checksums keep using the raw upstream version. Rationale comment lives
above `pkgname` in each conflicting APKBUILD. Current conflicts: `sd-tools`,
`turnstile` (Alpine edge/testing), `polkit` (community), `vector-openrc`
(Alpine 3.25's 0.62 dropped the initd — ours ships the proven 0.55 one).

### Current pins (latest upstream tags verified 2026-09-10)

| Package | Our pkgver | Upstream latest tag | Status |
|---------|-----------|---------------------|--------|
| `dinit-chimera` | 0.99.24 | v0.99.24 (2026-03-02) | ✅ on latest |
| `sd-tools` | 989.0.99.0 | v0.99.0 (only tag) | ✅ rebuilt — Alpine's build segfaults (upstream #5), 989 override wins |
| `turnstile` | 989.0.1.11 | v0.1.11 (2025-10-12) | ✅ on latest — 989 override wins over Alpine edge/testing 0.1.11-r2 |
| `polkit` | 989.127 | Alpine aports pins polkit-org **127** release | ✅ patched build — 989 override wins over Alpine community 127-r2 |
| `getty-dinit`, `*-dinit` | ours | no upstream (service files) | policy n/a — reviewed in PR |

## sd-tools APKBUILD — 989 override (Alpine's build is broken)

> **Built.** Alpine community ships `sd-tools 0.99.0-r3` (v3.24 + edge,
> maintainer Achill Gilgenast) providing `cmd:sd-tmpfiles` + `cmd:sd-sysusers`,
> but it segfaults at runtime (GCC use-after-scope in `tmpfiles`
> `CONF_PATHS_STRV`; their `check()` never runs `--create`). FeralOS builds it
> with the static-storage patch and `pkgver=989.0.99.0-r0` so apk always
> selects our build over Alpine's. Live APKBUILD: `src/sd-tools/APKBUILD`;
> removal/reinstate history in `STATUS.md`.

Upstream: C (gnu11) meson project, **only tag `v0.99.0`**, deps `libcap`
(required) + `libacl` (boolean option `acl`), tests option available.
Binaries: `sd-tmpfiles` (src/tmpfiles), `sd-sysusers` (src/sysusers).

```bash
_upstream=0.99.0                    # raw upstream version (source/builddir)
pkgname=sd-tools
pkgver=989.$_upstream               # override series: always beats Alpine
pkgrel=0
source="$pkgname-$_upstream.tar.gz::https://github.com/chimera-linux/sd-tools/archive/refs/tags/v$_upstream.tar.gz
	tmpfiles-config-dirs-lifetime.patch"
builddir="$srcdir"/$pkgname-$_upstream   # tarball dir = upstream version

build() {
	# plain meson (NOT abuild-meson: keep our explicit option), RULE 5:
	# all optional deps enabled
	meson setup --prefix=/usr --buildtype=plain -Dacl=enabled . output
	meson compile -C output
}
```

## dinit-chimera APKBUILD (draft)

```bash
maintainer="FeralOS <dev@feralos.org>"
pkgname=dinit-chimera
pkgver=0.99.24                      # bump = update whole boot suite
pkgrel=0
pkgdesc="Dinit core service suite (Chimera upstream) for FeralOS"
url="https://github.com/chimera-linux/dinit-chimera"
arch="all"
license="BSD-2-Clause"
depends="dinit sd-tools snooze eudev tzdata util-linux-misc"
makedepends="meson kmod-dev linux-headers"
subpackages="$pkgname-doc"
source="$pkgname-$pkgver.tar.gz::https://github.com/chimera-linux/dinit-chimera/archive/refs/tags/v$pkgver.tar.gz
	dinit-devd
	dinit-cryptdisks"
options="!check"                    # upstream has no test suite

build() {
	# plain meson setup (NOT abuild-meson: it auto-passes --sbindir which
	# conflicts with our -Dsbindir=bin)
	# -Dsbindir=bin: upstream hardcodes dinit_path=$prefix/sbindir/dinit while
	# Alpine installs dinit to /usr/bin/dinit — bin keeps the @DINIT_PATH@
	# substitution correct; the only other sbin file (init wrapper) is
	# relocated in package() anyway
	# -Ddinit-sulogin-path: busybox sulogin on Alpine (upstream default is
	# /usr/sbin/sulogin)
	meson setup \
		--prefix=/usr \
		--buildtype=plain \
		-Ddefault-path-env=/usr/bin \
		-Dsbindir=bin \
		-Ddinit-sulogin-path=/sbin/sulogin \
		. output
	meson compile -C output
}

package() {
	DESTDIR="$pkgdir" meson install --no-rebuild -C output

	# init wrapper: meson installs it to /usr/bin/init (sbindir=bin) —
	# relocate for OpenRC coexistence; kernel cmdline uses
	# init=/usr/libexec/dinit/init
	mkdir -p "$pkgdir/usr/libexec/dinit"
	mv "$pkgdir/usr/bin/init" "$pkgdir/usr/libexec/dinit/init"

	install -Dm755 "$srcdir/dinit-devd"      "$pkgdir/usr/libexec/dinit-devd"
	install -Dm755 "$srcdir/dinit-cryptdisks" "$pkgdir/usr/libexec/dinit-cryptdisks"

	# hardening sysctls (ported from FeralOS hardening feature)
	install -Dm644 "$srcdir/10-feralos.conf" "$pkgdir/usr/lib/sysctl.d/10-feralos.conf"
}
```

### meson options consumed (upstream `meson_options.txt`)

`bless-boot-path`, `dinit-console-path`, `dinit-cryptdisks-path`, `dinit-devd-path`,
`dinit-sulogin-path`, `default-path-env`. Unset options fall back to upstream defaults
(`/usr/libexec/…`, sulogin `/usr/sbin/sulogin`).

### What the package installs (paths after our `prepare()` srvdir override)

```
/lib/dinit.d/                       # 52+1 service files (boot, system, early-*, targets…)
/lib/dinit.d/early/scripts/         # ~35 shell scripts (@SCRIPT_PATH@-substituted)
/lib/dinit.d/early/helpers/         # 12 SEPARATE small binaries (see table below)
/lib/dinit.d/man/                   # man pages
/usr/lib/tmpfiles.d/                # dinit.conf, utmp.conf (libdir-relative, unchanged)
/usr/lib/sysctl.d/                  # upstream defaults
```

### Divergence from upstream v0.99.24 (exact)

Source = upstream tarball, **zero patches**, nothing removed. All content identical
(52+1 services, 35+1 scripts, 12 helpers, shutdown-hook, tmpfiles.d, man page).

**Deliberate divergences** (3 — forced by Alpine ≠ Chimera paths):

| # | Item | Upstream | Ours | Reason |
|---|------|----------|------|--------|
| 1 | init wrapper | `/usr/sbin/init` (replaces system init) | `/usr/libexec/dinit/init` | OpenRC coexistence; switch via cmdline `init=` |
| 2 | `@DINIT_PATH@` | `/usr/sbin/dinit` (hardcoded `sbindir`) | `/usr/bin/dinit` (`-Dsbindir=bin`) | Alpine ships dinit in `/usr/bin` |
| 3 | sulogin (recovery) | `/usr/sbin/sulogin` (shadow) | `/sbin/sulogin` (busybox) | different provider on Alpine |

Same as Chimera's own build: `-Ddefault-path-env=/usr/bin`.

**Gaps vs upstream** (missing, planned/documented):

| # | What | State | Impact |
|---|------|-------|--------|
| 1 | **`dinit-devd` hook** — MANDATORY stable contract | ❌ Step 2b (next) | without it: no udevd → devices dead at boot. THE blocking gap |
| 2 | `dinit-cryptdisks` hook (non-root crypttab) | ❌ Step 2c | LUKS non-root only (e.g. raid0 swap) — needed by btrfsStandardServer |
| 3 | `dinit-console` hook (keymap/font) | 📦 Step 2e (user-requested; kbd loadkmap/setfont) | console keymap/font on TTY |
| 4 | `systemd-bless-boot` binary | 📦 Step 2g (package from systemd; absent on Alpine) | **SAFE no-op on our UKI stack** (script double-guard verified: `-x` check + case fallback → exit 0; nothing depends on the service) — functional for future systemd-boot A/B users |
| 5 | kdump tools (kexec-tools + makedumpfile) | 📦 Step 2f (both on Alpine community) | enables upstream kdump services |
| 6 | real udev device monitor | dummy `-none` = **upstream default** | `device@` deps unused in the boot chain — backlog |

Absent optional tool deps (lvm2, mdadm, zfs, dmraid, procps) behave exactly like
a minimal Chimera install: upstream oneshots exit 0 when tools are missing.

### Compiled helpers (early/helpers/meson.build — one executable per .cc)

| Binary | What it does (source-verified) | Notes |
|--------|-------------------------------|-------|
| `mnt` | **multicall** (`mnt-service` symlink): `prepare` (all pseudo-fs + root remount + propagation in one shot), `root-rw` (fstab-aware remount), `supervise` (supervised mount via /proc/self/mounts poll → powers `.mount` services), `try`/`rmnt`/`umnt`/`getent`/`is`. Loop devices, `UUID=`/`LABEL=`, fallback to `/sbin/mount.<fstype>` | **NOT replaceable with `mount`** — zero external deps |
| `kmod` | loads `/etc/modules` + `modules-load.d/` post-root | the only one linking **libkmod**; complements booster (initramfs ≠ runtime) |
| `hwclock` / `swclock` | RTC / swclock, shared semantics (`clock_common.hh`) | busybox/util-linux equivalents exist but are not swappable without patching upstream scripts |
| `sysctl` | sysctl.d processing with precedence | equivalent: `util-linux sysctl --system`; same reason to keep it |
| `swap` | fstab swapon/off | — |
| `seedrng` | persistent RNG seeding | — |
| `lo` | loopback up | — |
| `binfmt` | registers binfmt.d | — |
| `zram` | zram setup from dinit-zram.conf | — |
| `devmon` + `devclient` | **dummy** device monitor (`-none` provider) | replaceable by a real udev monitor in the future |

**uutils compatibility**: helpers = pure C++ syscalls (zero coreutils); scripts = `awk`/`grep`/`sed`/`mkdir`/`mount -a` — restricted POSIX, zero GNU-vs-BSD diverging flags. Upstream runs on **chimerautils** (C port of BSD utilities from FreeBSD) and is tested on GNU and busybox too — README: *"We test chimerautils. Others are supported (GNU, busybox, etc.)"*. The POSIX common denominator covers **uutils** (bug-for-bug GNU) without friction; fallback: busybox, already present on Alpine.

## dinit-devd hook [FeralOS — the one mandatory glue file]

Per dinit-chimera README contract (start/stop/settle/trigger):

```sh
#!/bin/sh
# FeralOS: eudev backend for dinit-chimera device management
# paths VERIFIED from Alpine eudev APKBUILD: --sbindir=/sbin --bindir=/bin
case "$1" in
    start)  exec /sbin/udevd --daemon ;;
    stop)   /bin/udevadm control -e ;;
    settle) exec /bin/udevadm settle ;;
    trigger) exec /bin/udevadm trigger --action=add ;;
esac
echo "unknown action: $1" >&2
exit 1
```

> Resolved: `udevd` = `/sbin/udevd`, `udevadm` = `/bin/udevadm` (eudev builds with
> `--sbindir=/sbin --bindir=/bin`; Chimera's `/usr/libexec/udevd` is systemd-udevd
> and does not apply to eudev).

## dinit-cryptdisks hook [FeralOS]

For non-root dmcrypt (`/etc/crypttab`, e.g. LUKS swap on raid0 — root LUKS stays in
booster initramfs, untouched):

```sh
#!/bin/sh
# FeralOS: /etc/crypttab handling (early= or remaining= / start|stop)
[ -r /etc/crypttab ] || exit 0
case "$1-$2" in
    early-start|remaining-start)
        while read -r name dev key opts; do
            case "$name" in ''|'#'*) continue ;; esac
            cryptsetup open "$dev" "$name" ${key:+--key-file "$key"} || exit 1
        done < /etc/crypttab ;;
    *-stop)
        while read -r name dev key opts; do
            case "$name" in ''|'#'*) continue ;; esac
            cryptsetup close "$name" || true
        done < /etc/crypttab ;;
esac
```

(Semantics mirror Chimera's documented hook: arg1 = `early|remaining`, arg2 = `start|stop`.
Refine against `early/scripts/cryptdisks.sh` at impl time.)

## turnstile (Phase 4 — 4th upstream package, chimera-linux org)

Session/login tracker, originally `dinit-userservd`: spawns `dinit --user` at
login. Dinit backend = upstream reference (requires dinit ≥0.16; Alpine 0.21 ✓).
Base: the Alpine edge/testing APKBUILD (ptrcnull — same maintainer as dinit),
adapted. FeralOS overrides the Alpine package name: `_upstream=0.1.11`,
`pkgver=989.0.1.11` — ours always wins over Alpine edge/testing 0.1.11-r2.

```bash
_upstream=0.1.11                    # raw upstream version (source/builddir)
pkgname=turnstile
pkgver=989.$_upstream               # override series: always beats Alpine
pkgrel=0
pkgdesc="Independent session/login tracker"
url="https://github.com/chimera-linux/turnstile"
arch="all"
license="BSD-2-Clause"
depends="linux-pam"                 # pam_turnstile.so links libpam
makedepends="linux-pam-dev meson scdoc"
subpackages="$pkgname-doc"
source="$pkgname-$_upstream.tar.gz::https://github.com/chimera-linux/turnstile/archive/refs/tags/v$_upstream.tar.gz"
builddir="$srcdir"/$pkgname-$_upstream   # tarball dir = upstream version

build() {
	abuild-meson -Db_lto=true -Ddinit=enabled -Dmanage_rundir=true . output
	meson compile -C output
}

package() {
	DESTDIR="$pkgdir" meson install --no-rebuild -C output
	# upstream data/dinit/turnstiled installs to /etc/dinit.d/turnstiled
	# (dinit IS PID 1 on FeralOS; Alpine's no-system-dinit.patch NOT applied)
}
```

Installs: `turnstiled` (daemon, root), `pam_turnstile.so`, backend `dinit`
(shell script), `turnstiled.conf` (`backend = dinit`, `manage_rundir = true`).

**PAM setup (installer-side, Phase 4):**
- turnstiled PAM stack: `session optional pam_elogind.so` → elogind registers the
  session (seat/power stay with elogind)
- display manager PAM (greetd/sddm): `session optional pam_turnstile.so`

**What it solves:** `XDG_RUNTIME_DIR`, post-logout lingering, D-Bus session bus
export (`dinitctl setenv` in the user dbus service), **DMS as a real dinit user
service** (replaces the OpenRC async hack in `desktops/niri.go`).

**polkit caveat — RESOLVED with patch (decided):** user service processes (DMS
reboot/poweroff) live in the `turnstiled` PAM session (no seat) → `allow_active`
denied without a patch. Fix: Chimera's `turnstile.patch`
(cports `main/polkit/patches/turnstile.patch`, q66 2023, 1 hunk in
`polkitbackendsessionmonitor-systemd.c` — session whose service is `turnstiled`
→ ignore and fall back to `sd_uid_get_display`). **Versions aligned**: Chimera
polkit 127 = Alpine **v3.24/community** polkit 127-r2 (edge identical: same
build, same commit — coherent with our `branch: latest-stable`) → our aports
carries `polkit` (Alpine 127-r2 APKBUILD copy + patch; use the
`polkit-elogind` sub-package). Our build uses the 989 override series
(`_upstream=127`, `pkgver=989.127`), so it always wins over Alpine's 127-r2
(which also made the patch dead weight before — same pkgver, lower pkgrel).
The PAM file MUST be named exactly `turnstiled`
(upstream default ✓). Phases 1-3: patch NOT needed (dormant without turnstile).

**Verified: Alpine does NOT have the patch** — `community/polkit/` in aports
contains only APKBUILD + pam + initd (zero `patches/`); logical proof: Chimera
on the **same version 127** still carries the patch → if upstream 127 had it,
Chimera would have dropped it. Alpine's `-r2` is packaging-only (variant split,
openrc script).

## Future: `*-dinit` service packages (Phase 3)

Convention — files only, no scripts:

```bash
pkgname=sshd-dinit
depends="dinit-chimera openssh"

package() {
	# Alpine model: ship the service file only — install != enabled.
	# Enablement is rules-driven: dinitctl --offline -d /lib/dinit.d enable sshd
	install -Dm644 sshd "$pkgdir"/lib/dinit.d/sshd
}
```

`system` service picks `boot.d` up via `waits-for.d` — same mechanism Chimera uses for
its own packages.
