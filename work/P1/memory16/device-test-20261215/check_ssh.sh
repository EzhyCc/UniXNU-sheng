#!/usr/bin/env bash
find /root/sheng -maxdepth 6 \( -name tablet_ed25519 -o -name tablet-account -o -name known_hosts \) -print 2>/dev/null | head -20
python3 - <<'PY'
import socket
s=socket.socket(); s.settimeout(3)
try:
    s.connect(('<TABLET_LAN_IP>',22)); print('port22-open')
except Exception as e:
    print('port22-closed',e)
finally:
    s.close()
PY
