<p align="center"><img src="assets/qomero-logo-256.png" alt="Qomero logo" width="200"></p>

# Qomero (QMR)

> Renamed from Bolof. `QMR` is a **placeholder ticker**, not final.

Experimental CPU-mineable privacy coin. Fork of Monero v0.18.4.4 (CryptoNote, RingCT, RandomX).

## Consensus rules (implemented in this repo)
| | |
|---|---|
| Max supply | 30,000,000 QMR, 11 decimals |
| Block time | 60 s |
| Emission | `(supply - mined) >> 21` per block (half mined in ~2.77 years), then tail 0.1 QMR/min |
| Premine | **none**. The genesis reward (14.30511474609 QMR) is paid to a nothing-up-my-sleeve key nobody can spend (`ci`/`genesis.py`) |
| PoW | RandomX with own Argon2 salt `QomeroRX\x01` (not compatible with Monero/XMR pools or existing RandomX ASICs) |
| Difficulty | LWMA-1, N=60, fixed start difficulty for the first blocks, future time limit 10 min |
| Hard forks | genesis = v1, everything after = current protocol (v16) |
| Addresses | mainnet `Qo...`, testnet `co...`, stagenet `do...` ; ports P2P 31560 / RPC 31561 |
| Inherited from Monero | all Monero checkpoints, seed nodes, DNS update/checkpoint lookups **removed** |

## Honest status
* Parameter patch, genesis, hard-fork table, RandomX salt, LWMA, de-Monero-ification: **written**.
* LWMA tested standalone by simulation (stable ~60 s blocks after 10x and 100x hashrate jumps).
* Full build + smoke test run in GitHub Actions (`.github/workflows/qomero-build.yml`): check the Actions tab. Anything not green there is NOT verified.
* Not done yet: GUI wallet branding, Windows/macOS builds, seed nodes (you need your own), checkpoints, unit tests that still assume Monero numbers (`tests/` is not built).

## Before a public launch (do not skip)
1. Choose a **launch tag**: regenerate genesis with `python3 genesis.py <secret-launch-tag>` and put the 3 hex strings into `src/cryptonote_config.h`.
   Keep the tag private until launch day so nobody can pre-mine a hidden chain from the public genesis.
2. Run your own seed nodes (VPS) and add them in `src/p2p/net_node.inl` (`get_ip_seed_nodes`), then rebuild.
3. Tune `QOMERO_INITIAL_DIFFICULTY_MAINNET` in `src/cryptonote_config.h` to the hashrate you expect on day 1.
4. Publish the exact commit hash + binary hashes. After the first days add checkpoints in `src/checkpoints/checkpoints.cpp`.
5. Expect a young CPU chain to be vulnerable to 51% attacks / renting hashrate; keep confirmations high on exchanges.
