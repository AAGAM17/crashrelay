"""Monte Carlo model of getting a crash alert out of a mobile dead zone.

A rider crashes at a random point inside a stretch of highway with no
mobile signal. Without help, the alert waits until a passer-by stops and
someone drives to signal and calls 112. With CrashRelay, the phone
broadcasts the alert over Bluetooth Low Energy; the first passing
vehicle whose phone runs CrashRelay picks it up within range, carries
it, and sends it automatically the moment it reaches signal. Optional
roadside ESP32 relay nodes do the same from fixed points.

All inputs are assumptions stated in the README; they are meant to show
how the design behaves, not to predict real numbers.
"""
from dataclasses import dataclass
import numpy as np


@dataclass
class Scenario:
    dead_zone_km: float = 8.0        # length of the no-signal stretch
    traffic_veh_per_hr: float = 60.0 # vehicles passing, both directions
    app_share: float = 0.2           # share of passing vehicles carrying the app
    ble_range_m: float = 60.0        # usable phone-to-phone range at speed
    speed_kmh: float = 50.0          # passing vehicle speed
    p_handoff: float = 0.8           # chance a pass within range succeeds
    p_stop_help: float = 0.10        # chance a passing driver stops to help
    call_delay_min: float = 3.0      # time to notice, stop and decide to call


def _first_success(rate_per_min, p, rng, horizon_min):
    """Time of first success of a Poisson stream of trials, or inf."""
    if rate_per_min <= 0 or p <= 0:
        return np.inf
    t = rng.exponential(1 / (rate_per_min * p))
    return t if t <= horizon_min else np.inf


def time_to_alert(sc: Scenario, rng, horizon_min=240.0):
    """Return (baseline_min, crashrelay_min) for one crash."""
    pos = rng.uniform(0, sc.dead_zone_km)            # km from one edge
    rate = sc.traffic_veh_per_hr / 60.0               # vehicles per minute
    drive = lambda km: km / sc.speed_kmh * 60.0
    # Each passing vehicle heads to one edge; average distance to signal.
    to_edge = lambda: pos if rng.random() < 0.5 else sc.dead_zone_km - pos

    # Baseline: a passer-by stops, then must drive to signal to call.
    t_stop = _first_success(rate, sc.p_stop_help, rng, horizon_min)
    base = t_stop + sc.call_delay_min + drive(to_edge()) if np.isfinite(t_stop) else np.inf

    # CrashRelay: any app carrier passing within range picks the alert up
    # without stopping; it is sent automatically on reaching signal.
    t_pick = _first_success(rate, sc.app_share * sc.p_handoff, rng, horizon_min)
    relay = t_pick + drive(to_edge()) if np.isfinite(t_pick) else np.inf
    # A passer-by stopping also works for app users, take the faster path.
    return base, min(relay, base)


def run(sc: Scenario, n=20000, seed=7):
    rng = np.random.default_rng(seed)
    out = np.array([time_to_alert(sc, rng) for _ in range(n)])
    return out[:, 0], out[:, 1]


def summarise(x, horizon=240.0):
    sent = np.isfinite(x)
    x_ok = x[sent]
    return {
        "median_min": float(np.median(x_ok)) if sent.any() else float("inf"),
        "p90_min": float(np.percentile(x_ok, 90)) if sent.any() else float("inf"),
        "within_golden_hour": float(np.mean(np.where(sent, x, np.inf) <= 60.0)),
        "not_sent_in_4h": float(1 - sent.mean()),
    }
