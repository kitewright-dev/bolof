# Bolof (BLOF)

Experimental Monero v0.18.4.4 fork (CryptoNote + RandomX).

Applied so far (`bolof_patch.py` + manual fix):
- 30,000,000 BLOF max supply, 11 decimals, 60 s block time, no premine (genesis TODO)
- tail emission 0.1 BLOF/min, own address prefixes (bo / co / do), own ports and NETWORK_ID
- `BLOCK_REWARD_OVERESTIMATE` rescaled for 11 decimals

TODO: genesis block, hard-fork table, RandomX salt, LWMA difficulty, remove Monero checkpoints/seeds/DNS, GUI branding, build + testnet.

Status: patched only. NOT yet built or tested.
