"""Run both experiments and write results/ (tables and charts)."""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from crashrelay.detector import detect
from crashrelay.traces import GENERATORS
from crashrelay import relay_sim as rs

rng = np.random.default_rng(42)
N = 300
det = {}
for name, gen in GENERATORS.items():
    hits = 0
    reasons = {}
    for _ in range(N):
        t, acc, sp, is_crash = gen(rng)
        d = detect(t, acc, sp)
        hits += d.crashed
        reasons[d.reason] = reasons.get(d.reason, 0) + 1
    det[name] = {"traces": N, "alerts": hits, "alert_rate": hits / N,
                 "should_alert": name == "crash", "reasons": reasons}

relay = {}
traffic = [10, 20, 40, 60, 120, 240]
shares = [0.05, 0.1, 0.2, 0.4]
for v in traffic:
    for s in shares:
        b, r = rs.run(rs.Scenario(traffic_veh_per_hr=v, app_share=s), n=8000)
        relay[f"{v}_{s}"] = {"traffic": v, "app_share": s,
                             "baseline": rs.summarise(b), "crashrelay": rs.summarise(r)}

json.dump({"detector": det, "relay": relay}, open("results/results.json", "w"), indent=2)

# Chart 1: share of crashes alerted within the golden hour vs traffic
plt.figure(figsize=(8, 5))
base = [relay[f"{v}_0.2"]["baseline"]["within_golden_hour"] * 100 for v in traffic]
plt.plot(traffic, base, "o--", color="#6B7280", label="Today: wait for a passer-by to stop and call")
for s, c in zip(shares, ["#FDC9A6", "#FD9A5B", "#E8590C", "#9A3412"]):
    y = [relay[f"{v}_{s}"]["crashrelay"]["within_golden_hour"] * 100 for v in traffic]
    plt.plot(traffic, y, "o-", color=c, label=f"CrashRelay, {int(s*100)}% of vehicles carry the app")
plt.xscale("log"); plt.xticks(traffic, [str(x) for x in traffic])
plt.xlabel("Vehicles passing per hour (both directions)")
plt.ylabel("Crashes alerted within 60 minutes (%)")
plt.title("Simulated: alerts out of an 8 km no-signal stretch")
plt.ylim(0, 100); plt.grid(alpha=.3); plt.legend(fontsize=8); plt.tight_layout()
plt.savefig("results/golden_hour.png", dpi=160)

# Chart 2: median time to alert
plt.figure(figsize=(8, 5))
base = [relay[f"{v}_0.2"]["baseline"]["median_min"] for v in traffic]
rel = [relay[f"{v}_0.2"]["crashrelay"]["median_min"] for v in traffic]
plt.plot(traffic, base, "o--", color="#6B7280", label="Today")
plt.plot(traffic, rel, "o-", color="#E8590C", label="CrashRelay (20% of vehicles)")
plt.xscale("log"); plt.yscale("log"); plt.xticks(traffic, [str(x) for x in traffic])
plt.xlabel("Vehicles passing per hour"); plt.ylabel("Median minutes until help is called")
plt.title("Simulated median time to alert"); plt.grid(alpha=.3, which="both"); plt.legend(); plt.tight_layout()
plt.savefig("results/median_time.png", dpi=160)

# Print a markdown summary
print("| Trace type | Traces | Alerts | Should alert |\n|---|---|---|---|")
for k, v in det.items():
    print(f"| {k} | {v['traces']} | {v['alerts']} ({v['alert_rate']*100:.1f}%) | {'yes' if v['should_alert'] else 'no'} |")
print()
print("| Vehicles/hour | Today: median min | Today: within 60 min | CrashRelay 20%: median min | CrashRelay 20%: within 60 min |\n|---|---|---|---|---|")
for v in traffic:
    r = relay[f"{v}_0.2"]
    f = lambda x: "not sent" if not np.isfinite(x) else f"{x:.0f}"
    print(f"| {v} | {f(r['baseline']['median_min'])} | {r['baseline']['within_golden_hour']*100:.0f}% | {f(r['crashrelay']['median_min'])} | {r['crashrelay']['within_golden_hour']*100:.0f}% |")
