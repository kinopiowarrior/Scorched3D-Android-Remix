#!/bin/bash
# mocknet15.sh <case> <apk> -- "Bluetooth + Wi-Fi Direct" between two mocked phones on this machine.
#   wfd        the host makes a Wi-Fi Direct group; the joining phone gets its name over Bluetooth, joins it, and
#              the game moves onto Wi-Fi; the Wi-Fi way is taken away 20 s after it came up (twice), back after 8 s
#   lan        no Wi-Fi Direct on the joining phone; the host's own address is reachable (the same Wi-Fi network)
#   plainhost  the host has "Bluetooth" alone, the joining phone the tick: joined the plain way
#   plain      version 14's pair: neither phone knows of any of it
# (As it was run for version 15.  BIN is the mocked Android's binary, HOMES a directory with two home directories
# btA and btB that have been through a first start - scripts/run_mock_suite.sh leaves such -, BASE where the runs go.)
set -u
C=$1; APK=${2:?usage: mocknet15.sh <case> <apk>}
PORT=$(cd "$(dirname "$0")/../.." && pwd); T=$PORT/tests; R=$PORT/scripts/run_mock_test.sh
BASE=${BASE:-$HOME/work/mock15net}
export S3D_TEST_BASE=$BASE BIN=${BIN:-$HOME/work/build-host/game/scorched3d_androidmock} TIMEOUT=${TIMEOUT:-420}
mkdir -p $BASE
SRC=${HOMES:?HOMES=<directory with btA and btB>}
for h in A B; do [ -d "$BASE/$C-home$h" ] || cp -r "$SRC/bt$h" "$BASE/$C-home$h"; done
A="S3D_TEST_BT=1 S3D_TEST_BT_ADDRESS=AA:00:00:00:00:01"
B="S3D_TEST_BT=1 S3D_TEST_BT_ADDRESS=AA:00:00:00:00:02 S3D_TEST_BT_PAIRED=Host_phone=AA:00:00:00:00:01 S3D_TEST_NO_LAN=1"
HS=mock_btwifi_host.txt; JS=mock_btwifi_join.txt
XA=""; XB=""
case $C in
wfd) XA="S3D_TEST_P2P=1 S3D_TEST_TUNNEL_IPS=192.168.49.1 S3D_TEST_TUNNEL_DROP=20000 S3D_TEST_TUNNEL_RETRY=8000"; XB=$XA ;;
# (the joining phone has no Wi-Fi Direct at all; the host's address is one it can reach)
lan) XA="S3D_TEST_P2P=1 S3D_TEST_TUNNEL_IPS=127.0.0.1" ;;
plainhost) HS=mock_bt_host.txt ;;
plain) HS=mock_bt_host.txt; JS=mock_bt_join.txt ;;
esac
if [ -z "${CHECK_ONLY:-}" ]; then   # (CHECK_ONLY=1: the checks again, on the last run's logs)
rm -f /tmp/s3dmock-p2p-* /tmp/s3dmock-bt-*
MOCK_ENV="$A $XA" bash $R ${C}_host $T/$HS $BASE/$C-homeA 2400x1080 $APK > /tmp/mocknet_${C}_h.out 2>&1 &
sleep 20
MOCK_ENV="$B $XB" bash $R ${C}_join $T/$JS $BASE/$C-homeB 2400x1080 $APK > /tmp/mocknet_${C}_j.out 2>&1
wait
fi
H=$(ls -dt $BASE/${C}_host-* | head -1); J=$(ls -dt $BASE/${C}_join-* | head -1)
for d in $H $J; do printf '%-34s %s\n' "$(basename $d)" "$(grep -h 'RESULT' $d/log.txt | tail -1)"; done
python3 - "$C" "$H/log.txt" "$J/log.txt" "$BASE/$C-homeA/lastrun.txt" "$BASE/$C-homeB/lastrun.txt" <<'PY'
import re, sys
case, h, j = sys.argv[1], open(sys.argv[2], errors='replace').read(), open(sys.argv[3], errors='replace').read()
# (the game's own record of its last run: what the players were told is in there)
gh, gj = open(sys.argv[4], errors='replace').read(), open(sys.argv[5], errors='replace').read()
def n(text, pat): return len(re.findall(pat, text))
def check(ok, what):
    print('  %s %s' % ('ok ' if ok else 'BAD', what))
both_in_game = 'host_game' in h and 'join_game' in j and n(h, r'screenshot.*host_game3|host_game2') and n(j, r'join_game2')
check(n(h, 'ERROR') == 0 and n(j, 'ERROR') == 0, 'no errors in the two logs (%d, %d)' % (n(h, 'ERROR'), n(j, 'ERROR')))
check(both_in_game, 'both phones got into the game and stayed in it')
check(n(h, 'AddressSanitizer|runtime error') == 0 and n(j, 'AddressSanitizer|runtime error') == 0, 'no sanitizer lines')
if case in ('wfd', 'lan'):
    check(n(h, r'hosting for Bluetooth \+ Wi-Fi Direct started') == 1, 'the host has the second Bluetooth service and a door for Wi-Fi')
    check(n(j, r'connected to AA:00:00:00:00:01 \(the service for Bluetooth \+ Wi-Fi Direct\)') >= 1, 'the joining phone came to that service')
    check(n(j, r'the host can be reached over Wi-Fi at port \d+') >= 1, 'it was told where the host is over Wi-Fi')
    up_h, up_j = n(h, r'tunnel \d+ \(host\): the game now goes over Wi-Fi'), n(j, r'tunnel \d+ \(join\): the game now goes over Wi-Fi')
    check(up_h >= 1 and up_j >= 1, 'the game moved onto Wi-Fi on both phones (%d, %d times)' % (up_h, up_j))
if case == 'wfd':
    check(n(h, r'Wi-Fi Direct: a group, DIRECT-') >= 1 and n(h, r'has a name and a passphrase to pass on') >= 1, 'the host made a group and learnt its name and passphrase')
    check(n(j, r'and has a Wi-Fi Direct group to join') >= 1 and n(j, r'Wi-Fi Direct: joined the group DIRECT-\S+ by its name and passphrase') >= 1, 'the joining phone joined it by name')
    down_h, down_j = n(h, r'the game now goes over Bluetooth'), n(j, r'the game now goes over Bluetooth')
    check(down_h >= 1 and down_j >= 1 and up_h >= 2 and up_j >= 2, 'the Wi-Fi way was taken away and the game went on over Bluetooth, then back (%d, %d times down)' % (down_h, down_j))
    # (the game's record keeps its last fifty lines: what it said early in a run is gone from it by the end)
    check(n(gh, r'MobileNet: The connection now runs over Wi-Fi') >= 1 and n(gj, r'MobileNet: The connection now runs over Wi-Fi') >= 1 and
          n(gh, r'MobileNet: The connection is back on Bluetooth') >= 1 and n(gj, r'MobileNet: The connection is back on Bluetooth') >= 1, 'the players were told, both ways')
if case == 'lan':
    check(n(j, 'joined the group') == 0 and n(j, r'tunnel \d+ \(join\): trying the host at 127\.0\.0\.1') >= 1, 'no group was joined: the host was reached at its own address')
if case == 'plainhost':
    check(n(h, r'hosting for Bluetooth \+ Wi-Fi Direct') == 0, 'the host has only the plain Bluetooth service')
    check(n(j, r'connecting to AA:00:00:00:00:01 \(the service for Bluetooth \+ Wi-Fi Direct\) failed') >= 1 and
          n(j, r'Bluetooth: connected to AA:00:00:00:00:01\n') == 1, 'the joining phone asked for the new service, found none and joined the plain way')
    check(n(j, 'tunnel') == 0 and n(h, 'tunnel') == 0, 'no tunnel on either phone')
if case == 'plain':
    check(n(j, r'tunnel|for Bluetooth \+ Wi-Fi Direct') == 0 and n(h, r'tunnel|for Bluetooth \+ Wi-Fi Direct') == 0, 'nothing of the new kind on either phone')
PY
