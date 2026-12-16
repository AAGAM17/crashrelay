"""Synthetic phone sensor traces for testing the detector.

These are NOT real crash recordings. Crash pulses follow the half-sine
shape and 5 to 20 g range reported for motorcycle impacts; everyday
events (potholes, speed breakers, hard braking, dropped phones, a rider
stopping at a dhaba) are modelled from typical phone sensor ranges.
Real-world validation with recorded rides is listed as future work.
"""
import numpy as np

FS = 100  # Hz


def _base(duration_s, speed_kmh, rng):
    t = np.arange(0, duration_s, 1 / FS)
    acc = np.zeros((len(t), 3))
    acc[:, 2] = 9.81
    acc += rng.normal(0, 0.6, acc.shape)            # engine and road vibration
    speed = np.full(len(t), float(speed_kmh)) + rng.normal(0, 1.0, len(t))
    return t, acc, np.clip(speed, 0, None)


def _pulse(acc, t, t0, dur_s, peak_g, axis_vec):
    m = (t >= t0) & (t < t0 + dur_s)
    shape = np.sin(np.pi * (t[m] - t0) / dur_s)
    acc[m] += np.outer(shape * peak_g * 9.81, axis_vec)


def crash(rng):
    t, acc, sp = _base(40, rng.uniform(30, 80), rng)
    t0 = rng.uniform(8, 12)
    v = rng.normal(size=3); v /= np.linalg.norm(v)
    _pulse(acc, t, t0, rng.uniform(0.06, 0.15), rng.uniform(5, 20), v)
    stop = t0 + rng.uniform(0.5, 4.0)
    ramp = (t > t0) & (t < stop)
    sp[ramp] = np.interp(t[ramp], [t0, stop], [sp[ramp][0] if ramp.any() else 0, 0])
    sp[t >= stop] = rng.uniform(0, 1.5, (t >= stop).sum())
    still = t >= stop
    acc[still] = [0, 0, 9.81]
    acc[still] += rng.normal(0, 0.15, acc[still].shape)
    return t, acc, sp, True


def pothole(rng):
    t, acc, sp = _base(40, rng.uniform(30, 70), rng)
    for t0 in rng.uniform(5, 35, rng.integers(1, 5)):
        _pulse(acc, t, t0, rng.uniform(0.005, 0.015), rng.uniform(3, 6), [0, 0, 1])
    return t, acc, sp, False


def speed_breaker_then_stop(rng):
    t, acc, sp = _base(40, rng.uniform(25, 45), rng)
    t0 = rng.uniform(8, 12)
    _pulse(acc, t, t0, 0.08, rng.uniform(2.0, 3.5), [0, 0, 1])
    stop = t0 + 3
    sp[t >= stop] = 0
    acc[t >= stop] = [0, 0, 9.81]
    acc[t >= stop] += rng.normal(0, 0.15, acc[t >= stop].shape)
    return t, acc, sp, False


def hard_brake(rng):
    t, acc, sp = _base(40, rng.uniform(40, 80), rng)
    t0 = rng.uniform(8, 12)
    m = (t >= t0) & (t < t0 + 2.5)
    acc[m, 0] -= 0.9 * 9.81
    sp[m] = np.linspace(sp[m][0], 0, m.sum())
    sp[t >= t0 + 2.5] = 0
    return t, acc, sp, False


def dropped_phone(rng):
    t, acc, sp = _base(40, 0, rng)          # rider standing, phone falls
    sp[:] = 0
    t0 = rng.uniform(8, 12)
    _pulse(acc, t, t0, rng.uniform(0.02, 0.05), rng.uniform(6, 25), [0, 0, 1])
    acc[t > t0 + 0.1] = [0, 0, 9.81]
    return t, acc, sp, False


def fall_and_get_up(rng):
    """A crash where the rider gets up and walks away: no alert needed,
    but the countdown lets them cancel even if it fires."""
    t, acc, sp, _ = crash(rng)
    get_up = t > t[-1] - 30
    acc[get_up] += rng.normal(0, 2.5, acc[get_up].shape)
    sp[get_up] = rng.uniform(2, 6, get_up.sum())
    return t, acc, sp, False


GENERATORS = {
    "crash": crash,
    "pothole": pothole,
    "speed_breaker_then_stop": speed_breaker_then_stop,
    "hard_brake": hard_brake,
    "dropped_phone": dropped_phone,
    "fall_and_get_up": fall_and_get_up,
}
