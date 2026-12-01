#!/usr/bin/env python3
"""
Qomero (QMR) - consensus-parameter patcher for a Monero v0.18.x source tree.

Usage:   python3 qomero_patch.py /path/to/monero [--dry-run] [--no-scan]
Run it on a CLEAN git checkout, then review `git diff` before building.

What it changes (src/cryptonote_config.h only):
  * coin name / data dir          -> "qomero"
  * decimals 12 -> 11, every amount macro scaled by 1/10 (needed because
    30,000,000 coins x 10^12 would overflow uint64)
  * MONEY_SUPPLY                  -> 30,000,000 QMR
  * emission shift                -> 21  (half of supply in ~2.77 years)
  * tail emission                 -> 0.1 QMR per minute
  * block time                    -> 60 s
  * per network (main/test/stage) -> address prefixes, ports, NETWORK_ID

It fails LOUDLY (non-zero exit, nothing written) if any required pattern does
not match exactly once, so it can never half-patch a tree silently.

NOT touched here (needs the real source, see the checklist printed at the end):
genesis tx/nonce, hard-fork table, RandomX salt, difficulty algorithm,
checkpoints, seed nodes, DNS/update checks, GUI branding.
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path

DEC = 11
SUPPLY_COINS = 30_000_000
MONEY_SUPPLY = SUPPLY_COINS * 10 ** DEC
EMISSION_FACTOR = 21
TAIL_PER_MIN = 10 ** 10          # 0.1 QMR per minute
TARGET_SECONDS = 60
assert MONEY_SUPPLY < 2 ** 64

# Address tags were chosen so the first two characters are fixed:
#   mainnet "Qo"/"Qn"/"QS", testnet "co"/"cp"/"cs", stagenet "do"/"dp"/"ds"
NETS = {
    "mainnet":  dict(std=8206, integ=4878, sub=2828, p2p=31560, rpc=31561, zmq=31562, want=("Qo", "Qn", "QS")),
    "testnet":  dict(std=214, integ=3286, sub=13398, p2p=32560, rpc=32561, zmq=32562, want=("co", "cp", "cs")),
    "stagenet": dict(std=220, integ=2652, sub=12764, p2p=33560, rpc=33561, zmq=33562, want=("do", "dp", "ds")),
}

ALPH = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


class PatchError(Exception):
    pass


def _enc_block(b8):
    n = int.from_bytes(b8, "big")
    out = []
    for _ in range(11):
        n, r = divmod(n, 58)
        out.append(ALPH[r])
    return "".join(reversed(out))


def _varint(t):
    o = []
    while t >= 0x80:
        o.append((t & 0x7F) | 0x80)
        t >>= 7
    o.append(t)
    return bytes(o)


def prefix_chars(tag):
    """First two address characters for a 2-byte varint tag; error if unstable."""
    v = _varint(tag)
    if len(v) != 2:
        raise PatchError(f"tag {tag} is not a 2-byte varint")
    lo = _enc_block(v + (0).to_bytes(6, "big"))[:2]
    hi = _enc_block(v + ((1 << 48) - 1).to_bytes(6, "big"))[:2]
    if lo != hi:
        raise PatchError(f"tag {tag}: first two characters are not stable ({lo}..{hi})")
    return lo


def network_id(net):
    return hashlib.sha256(f"qomero/{net}/1".encode()).digest()[:16]


# ---------------------------------------------------------------- patch helpers
changes = []


def sub_once(text, pattern, repl, what, flags=0):
    new, n = re.subn(pattern, repl, text, flags=flags)
    if n != 1:
        raise PatchError(f"{what}: expected exactly 1 match, found {n}")
    changes.append(what)
    return new


def edit_define(text, name, fn, required=True):
    """Edit a numeric #define of the form  NAME 120 / NAME (20) / NAME ((uint64_t)123)."""
    pat = re.compile(
        rf"^(\s*#define\s+{name}\s+\(*(?:\(uint64_t\))?)(\d+)((?:U?L?L)?\)*)[^\n]*$",
        re.M,
    )
    ms = pat.findall(text)
    if len(ms) != 1:
        if required:
            raise PatchError(f"#define {name}: expected exactly 1 match, found {len(ms)}")
        changes.append(f"WARN optional #define {name} not found (matches={len(ms)}), left alone")
        return text
    old = int(ms[0][1])
    new = fn(old)

    def repl(m):
        return f"{m.group(1)}{new}{m.group(3)}  // qomero (was {old})"

    changes.append(f"{name}: {old} -> {new}")
    return pat.sub(repl, text, count=1)


def scale_down(div):
    def f(n):
        if n % div:
            raise PatchError(f"value {n} is not divisible by {div}")
        return n // div
    return f


def read_num(text, name):
    m = re.search(rf"^\s*#define\s+{name}\s+\(*(?:\(uint64_t\))?\s*(\d+)", text, re.M)
    if not m:
        raise PatchError(f"verify: cannot read #define {name}")
    return int(m.group(1))


def patch_net(sec, net, cfg):
    p = [
        (r"(CRYPTONOTE_PUBLIC_ADDRESS_BASE58_PREFIX\s*=\s*)\d+", cfg["std"], "std prefix"),
        (r"(CRYPTONOTE_PUBLIC_INTEGRATED_ADDRESS_BASE58_PREFIX\s*=\s*)\d+", cfg["integ"], "integrated prefix"),
        (r"(CRYPTONOTE_PUBLIC_SUBADDRESS_BASE58_PREFIX\s*=\s*)\d+", cfg["sub"], "subaddress prefix"),
        (r"(\bP2P_DEFAULT_PORT\s*=\s*)\d+", cfg["p2p"], "p2p port"),
        (r"(\bRPC_DEFAULT_PORT\s*=\s*)\d+", cfg["rpc"], "rpc port"),
        (r"(\bZMQ_RPC_DEFAULT_PORT\s*=\s*)\d+", cfg["zmq"], "zmq port"),
    ]
    for pat, val, what in p:
        sec = sub_once(sec, pat, lambda m, v=val: f"{m.group(1)}{v}", f"{net}: {what} -> {val}")
    nid = ", ".join(f"0x{b:02x}" for b in network_id(net))
    sec = sub_once(
        sec,
        r"(NETWORK_ID\s*=\s*)\{\s*\{.*?\}\s*\}",
        lambda m: f"{m.group(1)}{{ {{ {nid} }} }}",
        f"{net}: NETWORK_ID",
        flags=re.S,
    )
    return sec


def patch_header(text):
    if re.search(r'#define\s+CRYPTONOTE_NAME\s+"qomero"', text):
        raise PatchError("header already patched (CRYPTONOTE_NAME is qomero); refusing to scale amounts twice")
    # global macros
    text = edit_define(text, "CRYPTONOTE_DISPLAY_DECIMAL_POINT", lambda n: DEC)
    text = edit_define(text, "COIN", scale_down(10))
    text = edit_define(text, "EMISSION_SPEED_FACTOR_PER_MINUTE", lambda n: EMISSION_FACTOR)
    text = edit_define(text, "FINAL_SUBSIDY_PER_MINUTE", lambda n: TAIL_PER_MIN)
    text = edit_define(text, "DIFFICULTY_TARGET_V2", lambda n: TARGET_SECONDS)
    for name in ("FEE_PER_KB_OLD", "FEE_PER_KB", "FEE_PER_BYTE", "DYNAMIC_FEE_PER_KB_BASE_FEE",
                 "DYNAMIC_FEE_PER_KB_BASE_BLOCK_REWARD", "DEFAULT_DUST_THRESHOLD",
                 "BASE_REWARD_CLAMP_THRESHOLD"):
        text = edit_define(text, name, scale_down(10), required=False)
    text = sub_once(text, r'(#define\s+CRYPTONOTE_NAME\s+)"[^"]*"', r'\1"qomero"', "CRYPTONOTE_NAME -> qomero")
    text = sub_once(
        text,
        r"^(\s*#define\s+MONEY_SUPPLY\s+)[^\n]*$",
        lambda m: f"{m.group(1)}((uint64_t){MONEY_SUPPLY}ULL)  // qomero: {SUPPLY_COINS} QMR at {DEC} decimals",
        "MONEY_SUPPLY",
        flags=re.M,
    )
    # per-network sections: config{...} (mainnet), testnet, stagenet
    c = text.find("namespace config")
    t = text.find("namespace testnet", c)
    s = text.find("namespace stagenet", t)
    if not (0 <= c < t < s):
        raise PatchError("cannot locate namespace config / testnet / stagenet in this order")
    main, test, stage = text[c:t], text[t:s], text[s:]
    main = patch_net(main, "mainnet", NETS["mainnet"])
    test = patch_net(test, "testnet", NETS["testnet"])
    stage = patch_net(stage, "stagenet", NETS["stagenet"])
    return text[:c] + main + test + stage


def verify(text):
    """Re-read the patched header and check the economics hold."""
    assert read_num(text, "CRYPTONOTE_DISPLAY_DECIMAL_POINT") == DEC
    assert read_num(text, "COIN") == 10 ** DEC
    assert read_num(text, "MONEY_SUPPLY") == MONEY_SUPPLY < 2 ** 64
    assert read_num(text, "DIFFICULTY_TARGET_V2") == TARGET_SECONDS
    factor = read_num(text, "EMISSION_SPEED_FACTOR_PER_MINUTE") - (TARGET_SECONDS // 60 - 1)
    tail = read_num(text, "FINAL_SUBSIDY_PER_MINUTE") * (TARGET_SECONDS // 60)
    gen, h, half = 0, 0, None
    first = (MONEY_SUPPLY - gen) >> factor
    while True:
        base = (MONEY_SUPPLY - gen) >> factor
        if base < tail:
            break
        gen += base
        h += 1
        if half is None and gen >= MONEY_SUPPLY // 2:
            half = h
    assert gen < MONEY_SUPPLY
    bpy = 365 * 24 * 3600 // TARGET_SECONDS
    for net, cfg in NETS.items():
        got = (prefix_chars(cfg["std"]), prefix_chars(cfg["integ"]), prefix_chars(cfg["sub"]))
        assert got == cfg["want"], (net, got)
    print("VERIFY OK")
    print(f"  first block reward : {first / 10**DEC:.8f} QMR")
    print(f"  half emitted after : {half / bpy:.2f} years")
    print(f"  tail starts        : block {h} (~{h / bpy:.1f} years), {gen / 10**DEC:,.2f} QMR mined by then")
    print(f"  tail reward        : {tail / 10**DEC} QMR per block")
    for net, cfg in NETS.items():
        print(f"  {net:8s} addresses start: {cfg['want'][0]} (standard), {cfg['want'][1]} (integrated), {cfg['want'][2]} (sub)")


def scan(root):
    pat = re.compile(r"1000000000000|1e12|1E12|pow\(\s*10\s*,\s*12\s*\)")
    hits = []
    for p in sorted(root.glob("src/**/*")):
        if p.suffix in {".cpp", ".h", ".hpp", ".inl", ".c"} and p.is_file():
            for i, line in enumerate(p.read_text(errors="ignore").splitlines(), 1):
                if pat.search(line):
                    hits.append(f"{p.relative_to(root)}:{i}: {line.strip()[:110]}")
    print(f"\nSCAN: {len(hits)} lines mention 10^12 literals (review: they may assume 12 decimals)")
    for h in hits[:80]:
        print("  " + h)
    if len(hits) > 80:
        print(f"  ... {len(hits) - 80} more")


CHECKLIST = """
STILL TO DO (not done by this script - needs the real source):
  1. Genesis block: new genesis tx with a ZERO-value output (no premine), nonce, timestamp
  2. Hard-fork table (src/hardforks/hardforks.cpp): start directly at the current Monero version
  3. RandomX: custom salt (external/randomx/src/configuration.h) - new proof-of-work domain
  4. Difficulty: switch to LWMA for the new chain (young chains need fast retargeting)
  5. Remove Monero checkpoints, set own seed nodes, remove Monero DNS/update checks
  6. GUI wallet branding (name, icon, colours, default node)
  7. Build + test on a real machine: unit tests, mine on testnet/stagenet first
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-scan", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    hdr = root / "src" / "cryptonote_config.h"
    if not hdr.is_file():
        print(f"ERROR: {hdr} not found", file=sys.stderr)
        return 2
    try:
        new = patch_header(hdr.read_text())
        verify(new)
    except (PatchError, AssertionError) as e:
        print(f"FAILED, nothing written: {e!r}", file=sys.stderr)
        return 1
    print("\nCHANGES:")
    for c in changes:
        print("  " + c)
    if a.dry_run:
        print("\n(dry run: nothing written)")
    else:
        hdr.write_text(new)
        print(f"\nWrote {hdr}")
    if not a.no_scan:
        scan(root)
    print(CHECKLIST)
    return 0


if __name__ == "__main__":
    sys.exit(main())
