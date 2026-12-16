# CrashRelay

Crash detection for two-wheeler riders that still calls for help when there is no mobile signal.

**Theme:** 03, Emergency Care that Saves Crash Victims
**Stage:** working software proof of concept (detector + relay model), tested on synthetic data. Not yet tested on real rides.
**Team:** Aagam Shah (solo)

---

## 1. Theme and problem

When a two-wheeler rider crashes alone on a rural highway at night, nobody may know for a long time. Phone crash detection features exist, but they all need a mobile signal to call for help, and many highway stretches through hills, forests and farmland have none. The rider waits until a passer-by happens to stop, and then that person has to drive until they find signal before anyone can call 112.

Road deaths in India are rising in severity: in 2024, crashes caused 36.3 deaths per 100 accidents, up from 21.6 in 2005; rural areas had 70.8% of road deaths; and two-wheeler occupants were 46.2% of everyone killed (figures as published by the IIT Madras Centre of Excellence for Road Safety for this hackathon, from 2024 national road accident data). Every minute before help is called is time lost from the golden hour.

**Specific problem:** a crash alert from a rider's phone cannot leave a stretch of highway with no mobile signal until a person physically carries the news out.

## 2. Solution overview

CrashRelay is an app for riders' phones with two parts:

1. **Crash detector.** It reads the phone's accelerometer and GPS speed and declares a crash only when three things happen in order: a hard impact, the vehicle stopping, and the phone staying still. That sequence separates a crash from potholes, speed breakers, hard braking and dropped phones. The rider then has 15 seconds to tap Cancel, so a false alarm costs nothing.
2. **Offline relay.** If there is no signal, the phone broadcasts a small alert (location, time, impact strength) over Bluetooth Low Energy. Any passing vehicle whose driver or rider has CrashRelay picks it up without stopping, carries it, and sends it to 112 and the rider's emergency contacts the moment it reaches signal. Low-cost roadside relay boxes (ESP32 boards) can do the same from fixed points on known dead stretches.

**Who uses it:** two-wheeler riders, including delivery and commuter riders, and every driver who installs it, since each carrier makes the network stronger.

## 3. How it works

```
phone sensors (100 Hz accel + GPS speed)
        |
  detector.py: impact >= 4 g for >= 20 ms
             -> moving >= 20 km/h before, stopped <= 5 km/h within 6 s
             -> phone still for 10 s
        |
  15 s cancel countdown
        |
  signal?  yes -> send to 112 + emergency contacts
           no  -> BLE broadcast of signed alert (hops, ttl)
                     -> passing CrashRelay phone / roadside ESP32 stores it
                     -> sends it automatically on reaching signal
```

Code:
- `crashrelay/detector.py`: the crash detector (rule-based, explainable, runs on any phone).
- `crashrelay/traces.py`: synthetic sensor traces for six situations (crash, potholes, speed breaker then stop, hard braking, dropped phone, fall where the rider gets up).
- `crashrelay/relay_sim.py`: Monte Carlo model of how long an alert takes to leave a no-signal stretch, today versus with CrashRelay.
- `evaluate.py`: runs both experiments and writes `results/`.
- `demo.py`: one simulated crash, end to end.

## 4. Setup and run

```
python3 -m pip install -r requirements.txt
python3 demo.py        # one crash, end to end
python3 evaluate.py    # full results into results/
```

Python 3.10 or newer. No network or hardware needed.

## 5. Data and components

- **Data:** synthetic traces only (`traces.py`). Crash pulses are half-sine shocks of 5 to 20 g lasting 60 to 150 ms on a random axis; everyday events use typical phone sensor ranges. No real crash recordings were used, because none were available to us.
- **Components for the roadside relay (planned, not built):** ESP32 board with BLE, small solar panel and battery, weatherproof box. Estimated under ₹2,500 per unit in parts (an estimate, not a quote).

## 6. Results

### Detector, on 300 synthetic traces per situation

| Situation | Traces | Alerts | Should alert? |
|---|---|---|---|
| Crash | 300 | 300 (100%) | yes |
| Potholes | 300 | 0 | no |
| Speed breaker, then stopping | 300 | 63 (21%) | no |
| Hard braking | 300 | 0 | no |
| Dropped phone while standing | 300 | 0 | no |
| Fall, rider gets up and moves | 300 | 0 | no |

**Where it fails:** a hard hit on a speed breaker followed by stopping and parking still looks like a crash in 21% of our synthetic cases. In real use the 15-second cancel countdown catches these, but it would annoy riders, so the next step is tuning on real rides. The 100% crash detection is on synthetic crashes we generated ourselves, so it is an upper bound, not a real-world accuracy.

### Relay, simulated (8 km no-signal stretch, 20% of passing vehicles carry the app)

| Vehicles per hour | Today: median minutes to call | Today: called within 60 min | CrashRelay: median minutes | CrashRelay: within 60 min |
|---|---|---|---|---|
| 10 | 49 | 58% | 22 | 90% |
| 20 | 29 | 83% | 14 | 99% |
| 40 | 19 | 97% | 10 | 100% |
| 60 | 15 | 100% | 9 | 100% |

The gain is largest on quiet roads at night, exactly where riders die alone. Charts: `results/golden_hour.png`, `results/median_time.png`.

**Assumptions (all can be changed in `Scenario`):** 10% of passing drivers stop to help; it takes 3 minutes to notice, stop and decide to call; vehicles drive at 50 km/h; a pass within Bluetooth range hands over the alert 80% of the time. These are our assumptions, not measured values. Field measurement is the first pilot task.

**Not yet tested:** real rides, rain and night conditions, Bluetooth range between moving vehicles, battery drain.

## 7. Demo and pitch

- Demo: `python3 demo.py` (screen recording to be added).
- Pitch deck: `docs/CrashRelay_pitch.pdf`.

## 8. Team

Aagam Shah, B.Tech student at DJSCE, Mumbai. Built the detector, the simulation and this repository. Background: Coding Head of DJS Skylark (SAE Aero Design team; avionics and autonomous systems), team leader for a 6th-place national finish at Smart India Hackathon 2023, and winner of Hackanova with MeshLink, a Bluetooth mesh messaging prototype that this relay builds on.

Code written with help from Claude (Anthropic) as a coding assistant; design decisions, testing and results are mine. Libraries: NumPy, Matplotlib.
