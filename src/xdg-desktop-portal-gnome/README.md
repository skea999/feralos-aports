# xdg-desktop-portal-gnome (FeralOS override, real backend)

Port of Alpine community/xdg-desktop-portal-gnome **51.0**. Replaces the
former FeralOS empty shadow dummy (999.0.0) — niri's screencast needs it.

## Why

niri implements the **GNOME portal D-Bus APIs**:
`org.gnome.Mutter.ScreenCast` (built with `xdp-gnome-screencast`) and
`org.gnome.Shell.Screenshot`. `xdg-desktop-portal-gnome` is the backend that
speaks them; upstream niri ships `niri-portals.conf` with
`default=gnome;gtk;` and its wiki requires `xdg-desktop-portal-gnome`.
`xdg-desktop-portal-wlr` does **not** work on niri (no
wlr-output-management → `wlroots: no output found`; no chooser tools) —
OBS Studio and Discord/Electron ScreenCast failed on niriAshell because of
that (FeralOS had a 999 dummy shadowing this package and routed ScreenCast
to wlr).

FeralOS routing (`/etc/xdg-desktop-portal/niri-portals.conf`, shipped by
`niri-base-config`):

```
[preferred]
default=gtk;
org.freedesktop.impl.portal.ScreenCast=gnome;
org.freedesktop.impl.portal.Screenshot=gnome;
org.freedesktop.impl.portal.Secret=oo7-portal;
```

`default=gtk` keeps FileChooser (and all other generic interfaces) on the
GTK backend — that is why **nautilus is not needed**: xdp-gnome's
FileChooser talks to Nautilus, but we never route FileChooser to it.

## Deviations from Alpine

- `depends` drops `nautilus` (see above). Tracedeps still pull the
  `gnome-desktop` libs (`gnome-desktop`, `libgnome-bg-4`,
  `libgnome-desktop-4` — the only +3 packages on niriAshell; every other
  linked lib is already in the niri-family base).
- `-Dsystemd=disabled`, no `-systemd` subpackage: FeralOS uses dinit. The
  upstream D-Bus service file is still installed at
  `/usr/share/dbus-1/services/`, and is overridden in
  `$XDG_RUNTIME_DIR/dbus-1/services/` by
  `xdg-desktop-portal-gnome-user-dinit` (ADR-010) so activation starts the
  supervised dinit unit through `feralos-dbus-activate`.
- `pkgver=999.51.0`: outranks Alpine's `51.0` (name conflict override) and
  the retired empty dummy `999.0.0`.

## Update procedure (Alpine xdg-desktop-portal-gnome bump)

1. Fetch the new Alpine `community/xdg-desktop-portal-gnome/APKBUILD` and any
   patch files it lists (`gsettings-desktop-schemas-dep.patch`, ...).
2. Copy changed/new patches + update `source` + `sha512sums`. Keep our
   deviations: no `nautilus` in `depends`, `-Dsystemd=disabled`, no
   `-systemd` subpackage, `_upstream` / `pkgver=999.$_upstream`.
3. Check niri still implements the interfaces we route: build niri with
   `xdp-gnome-screencast` (`resources/niri-portals.conf` upstream) and check
   `gnome.portal` Interfaces still include ScreenCast/Screenshot.
4. Companion `xdg-desktop-portal-gnome-user-dinit` only changes when the
   binary path or bus name changes (`/usr/libexec/xdg-desktop-portal-gnome`,
   `org.freedesktop.impl.portal.desktop.gnome`).
5. Test: harness (`screencast_portal` selftest check + portal unit present),
   live OBS (Screen Capture PipeWire → dialog lists monitors/windows) and
   Discord ScreenCast.
