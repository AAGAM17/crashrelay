"""Walk through one simulated crash end to end.

python demo.py
"""
import json, time, uuid
import numpy as np
from crashrelay.detector import detect, Config
from crashrelay.traces import crash
from crashrelay import relay_sim as rs

rng = np.random.default_rng(3)
t, acc, sp, _ = crash(rng)
d = detect(t, acc, sp)
print(f"1. Sensor trace: 40 s at 100 Hz, rider at {sp[:500].mean():.0f} km/h")
print(f"2. Detector: crashed={d.crashed}, impact at {d.impact_time_s:.1f} s, peak {d.peak_g:.1f} g ({d.reason})")
print(f"3. Rider gets {Config().cancel_s:.0f} s to tap Cancel. No tap, so the alert is created:")
alert = {
    "type": "crash_alert", "id": str(uuid.uuid4())[:8],
    "lat": 20.2961, "lon": 85.8245,            # example location
    "detected_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "peak_g": round(d.peak_g, 1), "hops": 0, "ttl_hops": 8,
}
print("   " + json.dumps(alert))
print("4. No mobile signal. The phone broadcasts the alert over Bluetooth Low Energy.")
sc = rs.Scenario(traffic_veh_per_hr=40, app_share=0.2)
b, r = rs.run(sc, n=4000)
B, R = rs.summarise(b), rs.summarise(r)
print("5. A passing vehicle with the app picks it up and sends it as soon as it reaches signal.")
print(f"   Simulated over 4,000 crashes (8 km dead zone, 40 vehicles/hour, 20% carry the app):")
print(f"   median {R['median_min']:.0f} min to alert with CrashRelay vs {B['median_min']:.0f} min waiting for a passer-by to stop.")
