#!/bin/bash
# Automatic Raspberry Pi OS updates for WireHound. Run by install.sh; safe to run on its own:
#   sudo bash auto_updates.sh
set -euo pipefail
if [ "$(id -u)" -ne 0 ]; then echo "Please run with sudo:  sudo bash $0"; exit 1; fi
echo "== Automatic Raspberry Pi OS updates (security + Raspberry Pi packages, never auto-reboots)"
apt-get install -y unattended-upgrades
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
APT::Periodic::AutocleanInterval "7";
EOF
cat > /etc/apt/apt.conf.d/52wirehound-updates <<'EOF'
// Managed by the WireHound installer. Adds Debian point/stable updates and the Raspberry Pi
// repository (kernel, firmware, desktop) to Debian's default security updates.
Unattended-Upgrade::Origins-Pattern {
  "origin=Debian,codename=${distro_codename}-security,label=Debian-Security";
  "origin=Debian,codename=${distro_codename},label=Debian";
  "origin=Debian,codename=${distro_codename}-updates";
  "origin=Raspberry Pi Foundation,codename=${distro_codename},label=Raspberry Pi Foundation";
};
// A handheld tester must never restart by itself mid-test: the screen says when a reboot is due.
Unattended-Upgrade::Automatic-Reboot "false";
// Small steps, so shutting down in the middle of an update is safe.
Unattended-Upgrade::MinimalSteps "true";
Dpkg::Options { "--force-confdef"; "--force-confold"; };
EOF
# Also run as soon as a network connection comes up (the daily timers only catch up at boot).
# apt's periodic stamps stop this from running more than once a day.
mkdir -p /etc/NetworkManager/dispatcher.d
cat > /etc/NetworkManager/dispatcher.d/90-wirehound-updates <<'EOF'
#!/bin/sh
# WireHound: start the daily OS update check when the Pi gets online.
case "$2" in
  up|connectivity-change)
    [ "$CONNECTIVITY_STATE" = "NONE" ] && exit 0
    systemctl start --no-block apt-daily.service apt-daily-upgrade.service ;;
esac
exit 0
EOF
chmod 755 /etc/NetworkManager/dispatcher.d/90-wirehound-updates
systemctl enable --now apt-daily.timer apt-daily-upgrade.timer >/dev/null 2>&1 || true
echo "   done: updates run daily and whenever the Pi gets online; it never reboots by itself"
