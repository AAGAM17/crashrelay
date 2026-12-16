"""Crash detector for a two-wheeler rider's phone.

Works on a stream of samples from the phone's accelerometer (m/s^2, three
axes) and GPS speed (km/h). A crash is declared only when three things
happen in order, which is what separates a crash from a pothole, hard
braking or a dropped phone:

1. Impact: total acceleration above IMPACT_G for at least IMPACT_MIN_MS.
2. Stop: the vehicle was moving above MIN_SPEED_BEFORE before the impact
   and is below STOP_SPEED within STOP_WINDOW_S after it.
3. Stillness: the phone stays nearly still for STILL_S seconds.

After detection the rider gets CANCEL_S seconds to cancel before an alert
is sent, so a false alarm costs nothing.
"""
from dataclasses import dataclass
import numpy as np

G = 9.81


@dataclass
class Config:
    impact_g: float = 4.0          # total acceleration threshold, in g
    impact_min_ms: float = 20.0    # minimum duration above threshold
    min_speed_before: float = 20.0 # km/h, moving before impact
    stop_speed: float = 5.0        # km/h, stopped after impact
    stop_window_s: float = 6.0     # time allowed to come to a stop
    still_s: float = 10.0          # stillness needed after the stop
    still_std_g: float = 0.08      # max std of acceleration while still
    cancel_s: float = 15.0         # rider can cancel within this time


@dataclass
class Detection:
    crashed: bool
    impact_time_s: float | None
    peak_g: float
    reason: str


def detect(t, acc, speed, cfg: Config = Config()) -> Detection:
    """Return the first crash in a recorded trace.

    t: (N,) seconds, acc: (N, 3) m/s^2, speed: (N,) km/h, sampled together.
    """
    t = np.asarray(t, float)
    mag_g = np.linalg.norm(np.asarray(acc, float), axis=1) / G
    speed = np.asarray(speed, float)
    dt = np.median(np.diff(t))
    min_len = max(1, int(round(cfg.impact_min_ms / 1000 / dt)))

    above = mag_g >= cfg.impact_g
    peak = float(mag_g.max()) if len(mag_g) else 0.0
    i = 0
    n = len(t)
    last_reason = "no impact above threshold"
    while i < n:
        if not above[i]:
            i += 1
            continue
        j = i
        while j < n and above[j]:
            j += 1
        if j - i < min_len:
            last_reason = "spike too short (pothole or bump)"
            i = j
            continue
        t0 = t[i]
        before = speed[(t >= t0 - 2.0) & (t < t0)]
        if len(before) == 0 or before.max() < cfg.min_speed_before:
            last_reason = "not moving before impact (dropped phone)"
            i = j
            continue
        win = (t > t0) & (t <= t0 + cfg.stop_window_s)
        stopped_idx = np.where(win & (speed <= cfg.stop_speed))[0]
        if len(stopped_idx) == 0:
            last_reason = "kept moving after impact"
            i = j
            continue
        ts = t[stopped_idx[0]]
        still = (t >= ts) & (t <= ts + cfg.still_s)
        if t[-1] < ts + cfg.still_s:
            last_reason = "trace ended before stillness check"
            i = j
            continue
        if mag_g[still].std() > cfg.still_std_g or speed[still].max() > cfg.stop_speed:
            last_reason = "rider moving after stop (got up)"
            i = j
            continue
        return Detection(True, float(t0), peak, "impact, stop and stillness")
    return Detection(False, None, peak, last_reason)
