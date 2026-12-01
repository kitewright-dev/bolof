#!/data/data/com.termux/files/usr/bin/bash
# One-shot setup of a Qomero dev node on an Android phone (Termux). Safe to re-run.
# Run it from a file (not piped): curl -fsSLo qomero-setup.sh <url> && bash qomero-setup.sh
set -e
REPO=kitewright-dev/qomero
NAME=qomero            # dedicated proot container, pinned to Ubuntu 24.04 (what CI builds on)
pkg update -y
pkg install -y proot-distro python curl termux-api

# every proot call gets </dev/null so it can never swallow this script's own stdin
pd() { proot-distro login "$NAME" -- "$@" </dev/null; }

if ! proot-distro login "$NAME" -- true </dev/null >/dev/null 2>&1; then
  proot-distro install ubuntu:24.04 --name "$NAME" </dev/null
fi
echo "Container OS: $(pd sh -c '. /etc/os-release; echo $PRETTY_NAME')"

pd apt-get update -qq
BOOST='^libboost-(chrono|date-time|filesystem|locale|program-options|regex|serialization|system|thread)1\.83\.0(t64)?$'
pd bash -c "apt-get install -y -qq curl ca-certificates \$(apt-cache search --names-only '$BOOST' | cut -d' ' -f1)"
for p in libssl3t64 libzmq5 libunbound8 libsodium23 libunwind8 libreadline8t64 libhidapi-libusb0 libpgm-5.3-0t64 libusb-1.0-0 libexpat1 liblzma5; do
  pd apt-get install -y -qq "$p" >/dev/null 2>&1 || echo "note: could not install $p"
done

URL=https://github.com/$REPO/releases/download/arm64-latest
pd bash -c "cd /root && rm -rf qomero && curl -fL -o b.tgz $URL/qomero-linux-aarch64.tar.gz && \
  curl -fL -o b.sha $URL/qomero-linux-aarch64.tar.gz.sha256 && echo \"\$(cut -d' ' -f1 b.sha)  b.tgz\" | sha256sum -c - && tar xzf b.tgz && rm b.tgz b.sha"

echo "Checking shared libraries..."
MISSING=$(pd bash -c "ldd /root/qomero/qomerod | grep 'not found' || true")
if [ -n "$MISSING" ]; then echo "MISSING LIBRARIES:"; echo "$MISSING"; exit 1; fi
pd /root/qomero/qomerod --version

BIN=$PREFIX/bin
for t in qomerod qomero-wallet-cli qomero-wallet-rpc; do
  printf '#!/data/data/com.termux/files/usr/bin/bash\nexec proot-distro login %s -- /root/qomero/%s "$@"\n' "$NAME" "$t" > $BIN/$t
  chmod +x $BIN/$t
done
mkdir -p $PREFIX/share/qomero
curl -fsSL https://raw.githubusercontent.com/$REPO/main/termux/qomero-guard.py -o $PREFIX/share/qomero/qomero-guard.py
printf '#!/data/data/com.termux/files/usr/bin/bash\nexec python %s/share/qomero/qomero-guard.py "$@"\n' "$PREFIX" > $BIN/qomero-guard
chmod +x $BIN/qomero-guard
echo "Done. Next: qomero-wallet-cli --testnet   (create a wallet, copy its address)"
echo "Then:      qomero-guard --address <your co... address>"
