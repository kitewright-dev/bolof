# Contributing to Qomero

Thanks for looking. The project is young, so small, well-tested changes are the most useful.

## Ground rules
- **Consensus code is frozen-by-review.** Changes to supply, emission, difficulty, hard forks, PoW or address formats need an issue first and a clear rationale. Until mainnet launches they are still changeable, after launch they are not.
- Every PR must keep CI green: the build and the smoke test (`ci/smoke_test.py`) run on x86-64 and ARM64.
- Be honest in docs. If something is untested, say so.
- Never commit secrets (wallet seeds, keys, tokens). Report security issues privately via a GitHub security advisory, not a public issue.

## Where to start
- Pick an issue labelled `good first issue` or `help wanted`.
- Running a testnet node and reporting what breaks is a real contribution.
- Reviewing `src/cryptonote_basic/difficulty.cpp` (LWMA-1) and the emission math in `qomero_patch.py` is the single most valuable review.

## Dev loop
```
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTS=OFF -DBUILD_GUI_DEPS=OFF
cmake --build build -j$(nproc) --target daemon simplewallet wallet_rpc_server
python3 ci/smoke_test.py build/bin
```
