#!/bin/bash
# NetProbe installer - Raspberry Pi OS Bookworm (64-bit, with desktop), Pi 4B.
# Run on the Pi:   sudo bash /boot/firmware/netprobe/install/install.sh
# Safe to re-run (updates the app, keeps settings and results).
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run with sudo:  sudo bash $0"
  exit 1
fi

SRC="$(cd "$(dirname "$0")/.." && pwd)"
DEST=/opt/netprobe
DESKTOP_USER="${SUDO_USER:-$(getent passwd 1000 | cut -d: -f1)}"
DESKTOP_HOME="$(getent passwd "$DESKTOP_USER" | cut -d: -f6)"

echo "== NetProbe installer"
echo "   source:  $SRC"
echo "   install: $DEST"
echo "   kiosk user: $DESKTOP_USER"

echo "== 1/6 Packages (needs internet - Wi-Fi is fine)"
export DEBIAN_FRONTEND=noninteractive
echo "iperf3 iperf3/start_daemon boolean false" | debconf-set-selections
apt-get update
apt-get install -y \
  python3-fastapi python3-uvicorn python3-dnspython python3-scapy \
  lldpd ethtool iperf3 iputils-ping iproute2 curl wlr-randr \
  python3-smbus i2c-tools raspi-utils ieee-data

echo "== 2/6 App files -> $DEST"
mkdir -p "$DEST"
if [ "$SRC" != "$DEST" ]; then
  rm -rf "$DEST/netprobe" "$DEST/install"
  cp -r "$SRC/netprobe" "$SRC/install" "$DEST/"
fi
# files copied from the FAT boot partition: fix permissions and any CRLF line endings
find "$DEST" -type d -exec chmod 755 {} +
find "$DEST" -type f -exec chmod 644 {} +
sed -i 's/\r$//' "$DEST"/install/*.sh "$DEST"/install/*.service
chmod 755 "$DEST"/install/*.sh

echo "== 3/6 Settings and results folders"
mkdir -p /etc/netprobe /var/lib/netprobe/results
[ -f /etc/netprobe/settings.json ] || echo '{}' > /etc/netprobe/settings.json
[ -f /etc/netprobe/netprobe.env ] || cat > /etc/netprobe/netprobe.env <<'EOF'
# Address the web API listens on. 127.0.0.1 = only the Pi's own screen.
# 0.0.0.0 lets a laptop on the same network open http://<pi-ip>:8080
# (no login - only do that on a network you trust).
NETPROBE_LISTEN=127.0.0.1
EOF
[ -f /etc/netprobe/kiosk.env ] || cat > /etc/netprobe/kiosk.env <<'EOF'
# Screen rotation for the kiosk, if not set in Screen Configuration:
# normal | 90 | 180 | 270   (leave empty to not touch it)
ROTATE=
# Display output name (check with: wlr-randr)
OUTPUT=DSI-1
EOF

echo "== 4/6 lldpd: listen for LLDP + CDP + EDP + FDP on eth0, announce as an LLDP-MED endpoint"
cat > /etc/default/lldpd <<'EOF'
# Managed by NetProbe installer
# -M 1: send LLDP-MED (class 1, generic endpoint). Switches only send the voice VLAN
#       (LLDP-MED network policy) and extended PoE info to LLDP-MED endpoints.
DAEMON_ARGS="-c -e -f -s -M 1 -I eth0"
EOF
systemctl enable lldpd
systemctl restart lldpd

echo "== 5/6 NetProbe service"
install -m 644 "$DEST/install/netprobe.service" /etc/systemd/system/netprobe.service
systemctl daemon-reload
systemctl enable netprobe
systemctl restart netprobe

echo "== 5b Battery monitor (Geekworm X728): I2C on, netprobe-power service"
if command -v raspi-config >/dev/null; then raspi-config nonint do_i2c 0 || true; fi
install -m 644 "$DEST/install/netprobe-power.service" /etc/systemd/system/netprobe-power.service
systemctl daemon-reload
systemctl enable netprobe-power
systemctl restart netprobe-power
if systemctl list-unit-files | grep -qi x728; then
  echo "   NOTE: Geekworm x728 services found. Disable them, they use the same pins:"
  systemctl list-unit-files | grep -i x728 || true
fi

echo "== 6/6 Kiosk: open NetProbe full-screen at login"
if [ -n "$DESKTOP_HOME" ] && [ -d "$DESKTOP_HOME" ]; then
  # labwc (current Bookworm default)
  mkdir -p "$DESKTOP_HOME/.config/labwc"
  touch "$DESKTOP_HOME/.config/labwc/autostart"
  grep -q netprobe "$DESKTOP_HOME/.config/labwc/autostart" || \
    echo "/opt/netprobe/install/kiosk.sh &" >> "$DESKTOP_HOME/.config/labwc/autostart"
  # wayfire (older Bookworm images)
  if [ -f "$DESKTOP_HOME/.config/wayfire.ini" ] && ! grep -q netprobe "$DESKTOP_HOME/.config/wayfire.ini"; then
    if grep -q '^\[autostart\]' "$DESKTOP_HOME/.config/wayfire.ini"; then
      sed -i '/^\[autostart\]/a netprobe = /opt/netprobe/install/kiosk.sh' "$DESKTOP_HOME/.config/wayfire.ini"
    else
      printf '\n[autostart]\nnetprobe = /opt/netprobe/install/kiosk.sh\n' >> "$DESKTOP_HOME/.config/wayfire.ini"
    fi
  fi
  # Touchscreen: real touch input instead of Raspberry Pi OS's default "mouse emulation".
  # With emulation a swipe arrives as a mouse drag, so pages only scroll by dragging the scrollbar.
  # The user's own rc.xml (as Screen Configuration writes it) overrides the system one.
  LRC="$DESKTOP_HOME/.config/labwc/rc.xml"
  if [ -f "$LRC" ]; then
    sed -i 's/mouseEmulation="yes"/mouseEmulation="no"/g' "$LRC"
  elif grep -q '<touch ' /etc/xdg/labwc/rc.xml 2>/dev/null; then
    { echo '<?xml version="1.0"?>'
      echo '<openbox_config xmlns="http://openbox.org/3.4/rc">'
      grep '<touch ' /etc/xdg/labwc/rc.xml | sed 's/mouseEmulation="yes"/mouseEmulation="no"/'
      echo '</openbox_config>'; } > "$LRC"
  fi
  chown -R "$DESKTOP_USER": "$DESKTOP_HOME/.config"
  # NetProbe icon on the desktop and in the menu, to reopen it after "Exit to desktop"
  sed -i 's/\r$//' "$DEST/install/netprobe.desktop"
  install -m 644 "$DEST/install/netprobe.desktop" /usr/share/applications/netprobe.desktop
  mkdir -p "$DESKTOP_HOME/Desktop"
  # 644, not 755: an executable .desktop makes pcmanfm ask "Execute / Execute in terminal / Open"
  install -m 644 -o "$DESKTOP_USER" -g "$DESKTOP_USER" "$DEST/install/netprobe.desktop" "$DESKTOP_HOME/Desktop/netprobe.desktop"
  # open it with a double-click, no "Execute / Execute in terminal / Open" prompt
  FMCONF="$DESKTOP_HOME/.config/libfm/libfm.conf"
  mkdir -p "$(dirname "$FMCONF")"
  [ -f "$FMCONF" ] || cp /etc/xdg/libfm/libfm.conf "$FMCONF" 2>/dev/null || printf '[config]\n' > "$FMCONF"
  grep -q '^quick_exec=' "$FMCONF" && sed -i 's/^quick_exec=.*/quick_exec=1/' "$FMCONF" \
    || sed -i 's/^\[config\]$/[config]\nquick_exec=1/' "$FMCONF"
  chown -R "$DESKTOP_USER": "$(dirname "$FMCONF")"
  # Raspberry Pi OS's pcmanfm-pi keeps its own copy of the setting (and it wins over libfm.conf)
  PMCONF="$DESKTOP_HOME/.config/pcmanfm/default/pcmanfm.conf"
  if [ -f "$PMCONF" ]; then
    grep -q '^quick_exec=' "$PMCONF" && sed -i 's/^quick_exec=.*/quick_exec=1/' "$PMCONF" \
      || sed -i 's/^\[config\]$/[config]\nquick_exec=1/' "$PMCONF"
  else
    mkdir -p "$(dirname "$PMCONF")"; printf '[config]\nquick_exec=1\n' > "$PMCONF"
  fi
  chown -R "$DESKTOP_USER": "$DESKTOP_HOME/.config/pcmanfm"
  sudo -u "$DESKTOP_USER" gio set "$DESKTOP_HOME/Desktop/netprobe.desktop" metadata::trust true 2>/dev/null || true
fi

# Official Raspberry Pi Touch Display 2, 5" (720x1280 portrait panel on DSI) - WireHoundV2.
# Only runs when that screen is attached; the Waveshare 4.3" (800x480) setup above is unchanged.
# Found and tested on WireHoundV2 (Pi 4B, Raspberry Pi OS Trixie, Dec 2026).
TD2=""
for m in /sys/class/drm/card*-DSI-*/modes; do
  if [ "$(head -1 "$m" 2>/dev/null || true)" = "720x1280" ]; then TD2=1; fi
done
if [ -n "$TD2" ] && [ -n "$DESKTOP_HOME" ] && [ -d "$DESKTOP_HOME" ]; then
  echo "== 5\" Touch Display 2 found: extra touchscreen setup"
  DUID="$(id -u "$DESKTOP_USER")"
  # Trixie images don't include Chromium, which the kiosk needs
  if ! command -v chromium >/dev/null && ! command -v chromium-browser >/dev/null; then
    apt-get install -y chromium
  fi
  # 720 px wide: scale the kiosk so the page is laid out 500 CSS px wide, the same size as on the 4.3"
  grep -q '^EXTRA_FLAGS=' /etc/netprobe/kiosk.env || \
    echo 'EXTRA_FLAGS="--force-device-scale-factor=1.44"' >> /etc/netprobe/kiosk.env
  # A finger double-tap never counts as a double-click on the desktop, so open icons with one tap.
  # pcmanfm-pi reads this from its own pcmanfm.conf (single_click in libfm.conf is ignored).
  PMCONF="$DESKTOP_HOME/.config/pcmanfm/default/pcmanfm.conf"
  if grep -q '^single_click=' "$PMCONF"; then
    sed -i 's/^single_click=.*/single_click=1/' "$PMCONF"
  else
    sed -i 's/^\[config\]$/[config]\nsingle_click=1/' "$PMCONF"
  fi
  chown "$DESKTOP_USER": "$PMCONF"
  # After a tap the desktop icon's name tooltip stays on top of the kiosk. gtk-enable-tooltips is
  # ignored by GTK3 and labwc-pi deletes ~/.config/gtk-3.0/gtk.css at login, so hide tooltips in a
  # user copy of the Pi themes (the system theme + one rule). The hidden tooltip doesn't block taps.
  for T in PiXtrix PiXtrix_l PiXonyx PiXonyx_l; do
    [ -f "/usr/share/themes/$T/gtk-3.0/gtk.css" ] || continue
    D="$DESKTOP_HOME/.local/share/themes/$T/gtk-3.0"
    mkdir -p "$D"
    cat > "$D/gtk.css" <<EOF
/* WireHound: the Pi theme, with tooltips hidden (they stick on top of the kiosk after a touch tap). */
@import url("/usr/share/themes/$T/gtk-3.0/gtk.css");

tooltip, tooltip * { opacity: 0; background: transparent; border: none; box-shadow: none; padding: 0; margin: 0; min-width: 0; min-height: 0; font-size: 1px; color: transparent; }
EOF
  done
  chown -R "$DESKTOP_USER": "$DESKTOP_HOME/.local"
  # WireHound button on the taskbar (taskbar buttons handle touch reliably)
  SYSPANEL=/etc/xdg/wf-panel-pi/wf-panel-pi.ini
  PANEL="$DESKTOP_HOME/.config/wf-panel-pi/wf-panel-pi.ini"
  if [ -f "$SYSPANEL" ] || [ -f "$PANEL" ]; then
    mkdir -p "$(dirname "$PANEL")"
    if ! grep -q '^launchers=' "$PANEL" 2>/dev/null && [ -f "$SYSPANEL" ]; then
      # copy the system panel layout, so the user file doesn't drop the other widgets
      grep -q '^\[panel\]' "$PANEL" 2>/dev/null || printf '[panel]\n' >> "$PANEL"
      for k in launchers widgets_left widgets_right; do
        grep -q "^$k=" "$PANEL" && continue
        V="$(grep "^$k=" "$SYSPANEL" | head -1 || true)"
        if [ -n "$V" ]; then sed -i "s|^\[panel\]$|[panel]\n$V|" "$PANEL"; fi
      done
    fi
    if grep -q '^launchers=' "$PANEL" && ! grep -q '^launchers=.*netprobe' "$PANEL"; then
      sed -i 's/^launchers=/launchers=netprobe /' "$PANEL"
    fi
    chown -R "$DESKTOP_USER": "$(dirname "$PANEL")"
  fi
  # gio under plain sudo has no session bus and fails silently: use the desktop session's bus
  if [ -S "/run/user/$DUID/bus" ]; then
    sudo -u "$DESKTOP_USER" env XDG_RUNTIME_DIR="/run/user/$DUID" \
      DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$DUID/bus" \
      gio set "$DESKTOP_HOME/Desktop/netprobe.desktop" metadata::trust true 2>/dev/null || true
  fi
fi

bash "$DEST/install/auto_updates.sh"
# Wi-Fi power saving off: with it on, the Pi's Wi-Fi often misses the router's DHCP reply at boot,
# waits 90 s for an address, then reconnects (Wi-Fi took ~2 min to come up instead of ~15 s)
mkdir -p /etc/NetworkManager/conf.d
printf '[connection]\nwifi.powersave = 2\n' > /etc/NetworkManager/conf.d/wirehound-wifi-powersave.conf
# keep the screen on
if command -v raspi-config >/dev/null; then raspi-config nonint do_blanking 1 || true; fi

sleep 2
if curl -fs http://127.0.0.1:8080/api/status >/dev/null; then
  echo
  echo "NetProbe is running.  Reboot to start the full-screen kiosk:  sudo reboot"
else
  echo
  echo "Service did not answer yet. Check:  sudo journalctl -u netprobe -n 50"
fi
