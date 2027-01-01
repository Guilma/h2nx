#!/bin/bash
# System Link's tests, on a Linux PC: bash nx/tests/run-net-tests.sh [halo2-recomp's folder]
# With a copy of halo2-recomp, the other side of nic_test is that project's nvnet_link.c as it is.
# No game files, a few seconds, and nothing is sent to the network (loopback only).
set -eu
cd "$(dirname "$0")/../.."
peer=${1:-.}
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
k=xboxrecomp-toolkit/src/kernel
w="-Wl,--gc-sections -Wl,--wrap=sendto -Wl,--wrap=bind"
cc="${CC:-gcc} -std=gnu11 -O1 -g -pthread -ffunction-sections -fdata-sections -fno-strict-aliasing -w -Ixboxrecomp-toolkit/src -I$k"
san="-fsanitize=address,undefined"
plat=xboxrecomp-toolkit/src/platform/win32_compat.c
clock=xboxrecomp-toolkit/src/platform/host_time.c      # h2nx only: win32_compat.c's clock
mkdir "$out/n" "$out/s"

$cc $san nx/tests/crypto_test.c $k/kernel_crypto.c -Wl,--gc-sections -o "$out/crypto_test" &
$cc $san -Inx/src nx/tests/net_test.c nx/src/h2nx_net.c nx/src/h2nx_settings.c -o "$out/net_test" &
$cc $san -Inx/src nx/tests/settings_test.c nx/src/h2nx_settings.c -o "$out/settings_test" &
# the Switch's branch of the link, on the PC's threads and sockets
(
    for f in nvnet_link nvnet_nat; do $cc $san -U__linux__ -D__SWITCH__ -DXBOX_PAGEMAP=1 -c $k/$f.c -o "$out/nx_$f.o"; done
    $cc $san -DXBOX_PAGEMAP=1 nx/tests/nic_test.c $k/nvnet.c "$out/nx_nvnet_link.o" "$out/nx_nvnet_nat.o" $plat $clock $w -lm -o "$out/nic_test"
) &
${CC:-gcc} -std=gnu11 -O1 -pthread -ffunction-sections -fdata-sections -w -I"$peer/xboxrecomp-toolkit/src" -I"$peer/$k" \
    nx/tests/link_peer.c "$peer/$k/nvnet_link.c" "$peer/$plat" $([ ! -f "$peer/$clock" ] || echo "$peer/$clock") $w -lm -o "$out/link_peer" &
# the same, as a second Switch
(
    $cc -U__linux__ -D__SWITCH__ -DXBOX_PAGEMAP=1 -c $k/nvnet_link.c -o "$out/peer_nx.o"
    $cc -DPEER_IS_A_SWITCH nx/tests/link_peer.c "$out/peer_nx.o" $plat $clock $w -lm -o "$out/switch_peer"
) &
for j in $(jobs -p); do wait "$j"; done

bad=0
"$out/crypto_test" || bad=1
"$out/net_test" "$out/n" 2> "$out/net.log" || { cat "$out/net.log"; bad=1; }
"$out/settings_test" "$out/s/h2nx settings.txt" > "$out/set.log" 2>&1 || { grep FAIL "$out/set.log"; bad=1; }
tail -1 "$out/set.log"
# Two at a time, each with its own ports and a limit:
#   nic      the Switch's side against a PC's
#   server   two Switches that cannot hear each other, through server/h2nx_server.py
(
    cd "$out/n"
    RECOMP_NET_PORT=30741 timeout 40 ../link_peer 30 2> ../peer.log & p=$!
    r=0; timeout 40 ../nic_test > ../nic.out 2> ../nic.log || r=1
    kill $p || true; exit $r
) 2> /dev/null &
one=$!
root=$PWD
(
    cd "$out/s"
    timeout 40 python3 -I "$root/server/h2nx_server.py" --relay --bind 127.0.0.1 --port 30750 > ../server.log 2>&1 & s=$!
    # the server first: a console that waits says "I'm here" at once, then only every 10 s
    for _ in $(seq 50); do ! grep -q "is running" ../server.log || break; sleep 0.1; done
    RECOMP_NET_PORT=30761 RECOMP_NET_PEERS=127.0.0.1:30750 timeout 40 ../switch_peer 30 2> ../peer2.log & p=$!
    r=0
    RECOMP_NET_PORT=30760 NIC_TEST_PEER=127.0.0.1:30750 timeout 40 ../nic_test > ../nic2.out 2> ../nic2.log || r=1
    kill $p $s || true; wait $s || true; exit $r
) 2> /dev/null &
two=$!
ok=1; wait $one || ok=0
echo "a Switch and a PC:"
cat "$out/nic.out"; grep -E "FAIL|nic_test:|opening|open again|runtime error|ERROR" "$out/nic.log" || true
[ $ok = 1 ] || { bad=1; tail -40 "$out/nic.log"; echo ---; tail -20 "$out/peer.log"; }
ok=1; wait $two || ok=0
echo "two Switches, through the server:"
cat "$out/nic2.out"; grep -E "FAIL|nic_test:|runtime error|ERROR" "$out/nic2.log" || true
grep -E "^[+!-]" "$out/server.log" || true
[ $ok = 1 ] || { bad=1; tail -40 "$out/nic2.log"; echo ---; tail -20 "$out/peer2.log"; echo ---; cat "$out/server.log"; }
exit $bad
