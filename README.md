<p align="center"><img src="assets/qomero-logo-256.png" alt="Qomero" width="200"></p>

<h1 align="center">Qomero (QMR)</h1>
<p align="center"><b>Private money you can mine on a phone, built for networks that fight back.</b></p>

Qomero is an experimental privacy coin forked from Monero (CryptoNote + RingCT + RandomX) with its own chain, its own proof-of-work domain and a **fair launch: no premine, no dev fund**. It is aimed at people on restricted networks, where a 4 GB phone and a flaky connection are the normal case rather than the exception.

> **Status: pre-launch, experimental, unaudited.** There is no mainnet yet. Nothing here is an investment offer. Read the honest status table below before you run anything.

## Why it is interesting

| | |
|---|---|
| **Private by default** | Monero's stealth addresses, ring signatures and RingCT, inherited and not weakened |
| **Fair launch** | Genesis reward goes to a provably unspendable "nothing-up-my-sleeve" key (see `genesis.py`). Nobody holds a hidden premine |
| **CPU-mineable, own PoW domain** | RandomX with a custom salt, so Monero pools and hardware cannot mine it |
| **LWMA-1 difficulty** | Recovers within minutes after hashrate swings, which is what small chains need. Simulated at 10x and 100x jumps |
| **Mobile first** | CI builds and smoke-tests a native ARM64 binary; one script sets up a node in Termux |
| **Predictable emission** | 30,000,000 QMR main emission (11 decimals), 60 s blocks, then a small 0.1 QMR/min tail so miners are always paid |
| **Reproducible** | Every commit is built and smoke-tested in public CI, including real RandomX mining on testnet |

Full parameter table: [QOMERO_README.md](QOMERO_README.md).

## Try it on your phone (testnet, 5 minutes)

1. Install **Termux** and **Termux:API** from F-Droid.
2. In Termux:
   ```
   pkg install -y curl && curl -fsSL https://raw.githubusercontent.com/kitewright-dev/qomero/main/termux/setup.sh | bash
   ```
3. `qomero-wallet-cli --testnet` to create a wallet, then
   `python termux/qomero-guard.py --address <your co... address>` to mine only while the phone is cool and charged.

Desktop builds: see [README.monero.md](README.monero.md) for dependencies, then build the `daemon` and wallet targets with CMake.

## Honest status

| Area | State |
|---|---|
| Consensus changes (supply, emission, LWMA-1, genesis, hard-fork table, RandomX salt, address prefixes) | Implemented. LWMA tested by simulation. **Not independently reviewed** |
| Build + smoke test (x86-64 and ARM64, real mining on testnet) | In CI on every push, check the Actions tab. Anything not green is not verified |
| Public testnet, seed nodes, explorer | **Not yet.** Needs volunteers with a VPS |
| GUI wallet branding, Windows/macOS builds | Not done |
| Anti-censorship network layer (obfuscated P2P, bridges) | **Design stage only, not implemented** |
| Unit tests ported from Monero numbers | Not done (`tests/` is not built) |
| Mainnet launch | Not scheduled. Genesis tag, seeds and difficulty must be set first |

## Roadmap

1. **Public testnet:** seed nodes, faucet, block explorer
2. **Review:** independent look at the consensus patch (LWMA, emission, genesis)
3. **Censorship resistance:** pluggable transports for P2P and RPC, bridge nodes
4. **Wallets:** GUI wallet with Qomero branding, Android wallet
5. **Launch:** published commit and binary hashes, checkpoints, high confirmation guidance (young CPU chains are exposed to 51% attacks)

## Help wanted

Good first tasks are labelled in the [issue tracker](../../issues). Highest impact right now: run a testnet seed node, review the consensus patch, and help design the transport layer. See [CONTRIBUTING.md](CONTRIBUTING.md).

---

<div dir="rtl">

**خلاصه به فارسی:** Qomero یک کوین حریم‌خصوصی با ماینینگ CPU است که از Monero فورک شده، با زنجیره و الگوریتم اثبات کار مستقل، بدون premine و بدون سهم توسعه‌دهنده. هدفش شبکه‌هایی است که اینترنت محدود دارن و گوشی معمولی ابزار اصلیه. هنوز در مرحله‌ی آزمایشی و بدون ممیزی امنیتیه و mainnet نداره. مشارکت، از اجرای نود تست‌نت تا بازبینی کد، خیلی خوش‌آمده.

</div>

## License

Same as upstream Monero (BSD-3-Clause). See [LICENSE](LICENSE).
