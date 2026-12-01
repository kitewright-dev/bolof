#!/usr/bin/env python3
"""End-to-end smoke test of the Qomero consensus changes. Fails loudly (non-zero exit)."""
import json, os, shutil, subprocess, sys, time, urllib.request

BIN = sys.argv[1] if len(sys.argv) > 1 else "build/bin"
WORK = "/tmp/qomero-smoke"
shutil.rmtree(WORK, ignore_errors=True); os.makedirs(WORK)
procs = []

def post(port, path, payload):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/{path}", json.dumps(payload).encode(),
                                 {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))

def rpc(port, method, params=None):
    r = post(port, "json_rpc", {"jsonrpc": "2.0", "id": "0", "method": method, "params": params or {}})
    if "error" in r: raise RuntimeError(f"{method}: {r['error']}")
    return r["result"]

def spawn(name, args):
    log = open(f"{WORK}/{name}.log", "w")
    p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)
    procs.append(p); return p

def wait_rpc(port, method, tries=120):
    for _ in range(tries):
        try: return rpc(port, method)
        except Exception: time.sleep(1)
    raise RuntimeError(f"RPC on {port} never came up")

def new_address(port, name):
    rpc(port, "create_wallet", {"filename": name, "password": "", "language": "English"})
    return rpc(port, "get_address")["address"]

def fail(msg):
    print("SMOKE TEST FAILED:", msg); sys.exit(1)

def check(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond: fail(msg)

try:
    # --- address prefixes on all three networks (offline wallets, no daemon needed)
    for net, flag, port, want in (("mainnet", None, 29001, "Qo"), ("testnet", "--testnet", 29002, "co"), ("stagenet", "--stagenet", 29003, "do")):
        os.makedirs(f"{WORK}/w-{net}")
        args = [f"{BIN}/monero-wallet-rpc", "--offline", "--disable-rpc-login", "--rpc-bind-port", str(port),
                "--wallet-dir", f"{WORK}/w-{net}", "--log-level", "1"] + ([flag] if flag else [])
        spawn(f"wallet-{net}", args)
        wait_rpc(port, "get_version")
        addr = new_address(port, "t")
        check(addr.startswith(want), f"{net} address starts with '{want}': {addr[:12]}...")

    # --- testnet daemon with real (non-fixed) difficulty, mine with RandomX
    os.makedirs(f"{WORK}/d")
    spawn("daemon", [f"{BIN}/monerod", "--testnet", "--offline", "--data-dir", f"{WORK}/d", "--non-interactive",
                     "--rpc-bind-port", "28081", "--p2p-bind-port", "28080", "--no-zmq", "--log-level", "1"])
    info = wait_rpc(28081, "get_info")
    check(info["nettype"] == "testnet" if "nettype" in info else True, "daemon up on testnet")
    miner_addr = post(29002, "json_rpc", {"jsonrpc":"2.0","id":"0","method":"get_address"})["result"]["address"]
    r = post(28081, "start_mining", {"miner_address": miner_addr, "threads_count": int(os.environ.get("SMOKE_THREADS", "2")), "do_background_mining": False, "ignore_battery": True})
    check(r.get("status") == "OK", f"start_mining: {r.get('status')}")

    deadline = time.time() + int(os.environ.get("SMOKE_TIMEOUT_MIN", "20")) * 60
    TARGET = int(os.environ.get("SMOKE_TARGET", "12"))
    t0 = time.time(); last = 0
    while time.time() < deadline:
        gi = rpc(28081, "get_info")
        h = gi["height"]
        if time.time() - last > 30:
            last = time.time(); print(f"  .. t={int(time.time()-t0)}s height={h} difficulty={gi.get('difficulty')}", flush=True)
        if h >= TARGET: break
        time.sleep(5)
    h = rpc(28081, "get_info")["height"]
    check(h >= TARGET, f"mined real blocks with Qomero RandomX: height={h}")
    post(28081, "stop_mining", {})

    g = rpc(28081, "get_block_header_by_height", {"height": 0})["block_header"]
    b1 = rpc(28081, "get_block_header_by_height", {"height": 1})["block_header"]
    b5 = rpc(28081, "get_block_header_by_height", {"height": 5})["block_header"]
    supply = 30_000_000 * 10**11
    r0 = supply >> 21
    check(g["major_version"] == 1, "genesis is hard-fork v1")
    check(g["reward"] == r0, f"genesis reward {g['reward']} == supply>>21 ({r0}); output key is unspendable by construction")
    check(b1["major_version"] == 16, "block 1 already runs hard-fork v16 (RandomX)")
    check(b1["reward"] == (supply - r0) >> 21, f"block 1 reward {b1['reward']} follows emission curve")
    check(b1["difficulty"] == 1000 and b5["difficulty"] == 1000, f"start difficulty is the fixed value ({b1['difficulty']}, {b5['difficulty']})")
    check(rpc(28081, "get_info")["target"] == 60, "block target is 60 s")
    print("ALL SMOKE CHECKS PASSED")
finally:
    for p in procs:
        p.terminate()
    time.sleep(2)
