#!/data/data/com.termux/files/usr/bin/bash
# One-shot setup of a Bolof dev node on an Android phone (Termux). Safe to re-run.
set -e
REPO=kitewright-dev/bolof
pkg update -y && pkg install -y proot-distro python curl termux-api
proot-distro list | grep -q "ubuntu.*installed" || proot-distro install ubuntu
proot-distro login ubuntu -- bash -c "apt-get update -qq && apt-get install -y -qq curl ca-certificates \
  libboost-all-dev libssl3t64 libzmq5 libunbound8 libsodium23 libunwind8 libreadline8t64 libhidapi-libusb0 libpgm-5.3-0t64 >/dev/null"
URL=https://github.com/$REPO/releases/download/arm64-latest
proot-distro login ubuntu -- bash -c "cd /root && curl -fL -o b.tgz $URL/bolof-linux-aarch64.tar.gz && \
  curl -fL -o b.sha $URL/bolof-linux-aarch64.tar.gz.sha256 && sha256sum -c b.sha && tar xzf b.tgz && rm b.tgz b.sha"
BIN=$PREFIX/bin
for t in bolofd bolof-wallet-cli bolof-wallet-rpc; do
  printf '#!/data/data/com.termux/files/usr/bin/bash\nexec proot-distro login ubuntu -- /root/bolof/%s "$@"\n' "$t" > $BIN/$t
  chmod +x $BIN/$t
done
echo "Done. Next: bolof-wallet-cli --testnet   (create a wallet, copy its address)"
echo "Then:      python termux/bolof-guard.py --address <your co... address>"
