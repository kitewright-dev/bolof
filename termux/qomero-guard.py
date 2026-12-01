#!/usr/bin/env python3
"""Runs a Qomero testnet node on a phone and mines only while the phone is cool and charged enough.
Needs the Termux:API app + `pkg install termux-api`. Stdlib only."""
import argparse, json, subprocess, sys, time, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--address", required=True, help="testnet (co...) address to mine to")
ap.add_argument("--threads", type=int, default=2)
ap.add_argument("--max-temp", type=float, default=40.0, help="pause mining above this battery temp (C)")
ap.add_argument("--resume-temp", type=float, default=36.0)
ap.add_argument("--min-battery", type=int, default=30, help="pause below this %% when not charging")
ap.add_argument("--rpc-port", type=int, default=32561)
ap.add_argument("--offline", action="store_true", help="solo test: no p2p. A node with no peers never counts as synchronized, so start_mining answers BUSY without this")
a = ap.parse_args()

def battery():
    try:
        return json.loads(subprocess.check_output(["termux-battery-status"], timeout=10))
    except Exception:
        return None

def rpc(path, payload=None):
    req = urllib.request.Request(f"http://127.0.0.1:{a.rpc_port}/{path}", json.dumps(payload or {}).encode(),
                                 {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=15))

d = subprocess.Popen(["qomerod", "--testnet", "--non-interactive", "--rpc-bind-port", str(a.rpc_port), "--log-level", "0"] + (["--offline"] if a.offline else []))
mining = False
try:
    while d.poll() is None:
        time.sleep(20)
        b = battery()
        if b is None:
            print("no battery info (is Termux:API installed?) - pausing for safety"); want = False
        else:
            t, pct, plugged = b.get("temperature", 99), b.get("percentage", 0), b.get("plugged", "UNPLUGGED") != "UNPLUGGED"
            hot = t >= a.max_temp or (mining is False and t > a.resume_temp)
            low = (not plugged) and pct < a.min_battery
            want = not hot and not low
            print(f"temp={t}C bat={pct}% plugged={plugged} mining={mining} -> want={want}")
        try:
            if want and not mining:
                r = rpc("start_mining", {"miner_address": a.address, "threads_count": a.threads,
                                         "do_background_mining": False, "ignore_battery": True})
                print("start_mining ->", r)
                mining = r.get("status") == "OK"
            elif not want and mining:
                rpc("stop_mining"); mining = False; print("stop_mining (paused)")
            elif mining:
                try:
                    print("mining_status ->", {k: v for k, v in rpc("mining_status").items() if k in ("active", "speed", "threads_count", "address")})
                except Exception as e:
                    print("mining_status failed:", e)
        except Exception as e:
            print("rpc not ready yet:", e)
finally:
    try: rpc("stop_mining")
    except Exception: pass
    d.terminate()
