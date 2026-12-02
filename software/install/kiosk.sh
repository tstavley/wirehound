#!/bin/bash
# Started by the desktop at login: waits for NetProbe, then opens it full-screen.
URL=http://127.0.0.1:8080
ROTATE=""
OUTPUT=DSI-1
[ -f /etc/netprobe/kiosk.env ] && . /etc/netprobe/kiosk.env

for _ in $(seq 1 90); do
  curl -fs "$URL/api/status" >/dev/null && break
  sleep 1
done

if [ -n "$ROTATE" ] && command -v wlr-randr >/dev/null; then
  wlr-randr --output "$OUTPUT" --transform "$ROTATE" || true
fi

# After a power cut Chromium's lock files survive; if their old PID now belongs to another
# process, Chromium thinks it's already running and quits silently. Only one kiosk runs, so clear them.
if ! pgrep -f -- "--user-data-dir=$HOME/.config/netprobe-kiosk" >/dev/null; then
  rm -f "$HOME/.config/netprobe-kiosk/Singleton"{Lock,Socket,Cookie}
fi

# Chromium won't make a window narrower than 500 px, and the Waveshare in portrait is 480 px wide,
# so the page would be laid out 20 px too wide and the right edge cut off. On a narrow screen,
# scale the page so 500 CSS px fit the screen exactly.
SCALE_FLAG=""
if command -v wlr-randr >/dev/null; then
  W=$(wlr-randr --json 2>/dev/null | python3 -c '
import json, sys
for o in json.load(sys.stdin):
    if o.get("enabled"):
        m = next(m for m in o["modes"] if m.get("current"))
        w, h = m["width"], m["height"]
        if o.get("transform") in ("90", "270", "flipped-90", "flipped-270"):
            w, h = h, w
        print(int(w / o.get("scale", 1))); break' 2>/dev/null)
  if [ -n "$W" ] && [ "$W" -lt 500 ]; then
    SCALE_FLAG="--force-device-scale-factor=$(python3 -c "print(round($W / 500, 4))")"
  fi
fi

BROWSER="$(command -v chromium-browser || command -v chromium)"
exec "$BROWSER" --kiosk "$URL" $SCALE_FLAG $EXTRA_FLAGS \
  --noerrdialogs --disable-infobars --no-first-run \
  --disable-session-crashed-bubble --disable-features=Translate \
  --check-for-update-interval=31536000 --password-store=basic \
  --ozone-platform=wayland --touch-events=enabled \
  --user-data-dir="$HOME/.config/netprobe-kiosk"
