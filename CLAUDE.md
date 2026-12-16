# Facetracker_01: Raspberry Pi 5 + AI Camera face tracking with pan/tilt servos

Goal: the camera finds a face and two servos turn it so the face stays in the middle of the picture.

## Current status (2026-12-12)

**Written, not yet run on the hardware.** The Pico program compiles (PlatformIO, Mac). The Python scripts pass a
syntax check on the Mac, but they need the Pi 5 + AI Camera to run, so they're **untested**. Expect small fixes on the
first run, especially in `face_track.py`'s model output handling.
**Next:** set up the Pi (below), then run the 4 steps in order.

**GitHub:** private repo `https://github.com/cmcuna/Facetracker_01` (branch `main`). Push after each significant update.
**Lessons learned:** `LESSONS_LEARNED.md` collects what went wrong or surprised us, and what to do next time. Add to it
as the project goes.

## What is being built

A pan/tilt face tracker:
- **Raspberry Pi 5** with a **Raspberry Pi AI Camera** (IMX500) does the vision: it finds a face in each frame and
  works out how far it is from the centre.
- A **Raspberry Pi Pico 2** receives target angles from the Pi over USB and drives **two hobby servos** (pan = left/right,
  tilt = up/down) on a **pan/tilt bracket** with the camera on top, so the face stays centred.
- Built in small steps, each with its own script: camera check → servo check → face position only → full tracking.
- Later, possibly audio on the Pi (e.g. turn toward a voice), reusing ideas from `pico2-test`.

**Hardware the user has (2026-12-12):** Pi 5 (set up 2026-12-14: Raspberry Pi OS trixie, `facetracker.local`), Raspberry Pi AI Camera, servos + pan/tilt
bracket, and a Pico 2. **Bracket: "Pan-Tilt Servo Bracket Kit for SG90 & MG90S Micro Servos" (×1), with two micro
servos: **both MG90S** (metal gears; confirmed 2026-12-12).** MG90S: ~4.8–6 V, can pull ~0.7 A each when stalled. The Pico's
`PULSE_MIN_US = 500` / `PULSE_MAX_US = 2400` suit both; if a servo buzzes at the ends, narrow them (e.g. 600–2300).
**Servo supply (2026-12-12):** Apple USB adapter **A1358, 5 V 1 A** (USB-A), via a USB-A breakout or a cut USB cable.
OK for first tests but **marginal**: two MG90S can pull ~1.5 A when straining. If the servos twitch, stall or the
Pico resets when they move, that's the adapter running out of current. Help: a 470–1000 µF capacitor across
the servo + and −, lower `MAX_STEP` in `pico_servo`, keep the bracket free to move. Upgrade to 5 V ≥ 2 A later.
The user's 9 V battery is **not** usable (too much voltage for MG90S, too little current).
Still to confirm:
and whether it's the same Pico as the mic project or a second one.

## Progress log

1. **2026-12-12:** Project created. User's choices: Pi 5 for vision (brains), Pico 2 for the servos (muscles: smooth
   motion however busy the Pi is), and Mac + GitHub editing (edit on the Mac, push, `git pull` on the Pi). Wrote
   `save_snapshot.py`, `servo_test.py`, `face_track.py`, the `pico_servo` PlatformIO project and these notes. The Pico
   program compiles (RAM 1.9%, flash 1.3%); the Python scripts pass a syntax check but are **untested on the Pi**.
   Added `pico_servo` as its own folder in the VS Code workspace (for the PlatformIO buttons). Pushed to GitHub.

2. **2026-12-13:** Planned power and parts. Servo bench power: Arkare 5 V 3 A barrel adapter + DC-jack screw terminal
   (the Apple 5 V 1 A cube is only for gentle tests; a 9 V battery is ruled out). Pi 5: official 27 W USB-C supply.
   Everything plugs into an Anker 10 ft power strip (AC outlets). Battery pack (4×AA NiMH) is a follow-up after bench
   debugging. Added `docs/wiring_diagram.svg`. **User reports all parts ordered; most arrive ~2026-12-18.**
   ⏭️ **Resume here:** when parts arrive, unbox and check the AI Camera's cable/ribbon length, then Pi setup → step 1.

3. **2026-12-14:** **Arrived:** Arkare 5 V 3 A adapter (servo bench power) and the official Pi 27 W USB-C supply.
   Next: Pi on the new supply (check `vcgencmd get_config usb_max_current_enable` = 1), measure the Arkare's screw
   terminal (+5.0–5.2 V, polarity) with no servos attached, then Pi setup and step 1 (`save_snapshot.py`).

4. **2026-12-14:** Inventory taken: everything on hand except the **microSD card**, which was missing (the Pi had never
   been set up). Card bought and written with Raspberry Pi Imager on the Mac. **Pi 5 now running:** Raspberry Pi OS
   64-bit, **Debian 13 "trixie"**, hostname `facetracker` (192.168.1.202 on Wi-Fi), user `kuna`, login from the Mac with
   `ssh kuna@facetracker.local`. SSH was off at first boot ("Enable SSH" not ticked in Imager); fixed by creating an
   empty `ssh` file on the card's `bootfs` drive (`touch /Volumes/bootfs/ssh`). 27 W supply recognised
   (`usb_max_current_enable=1`). Next: `apt full-upgrade`, `apt install imx500-all python3-serial git`, connect the
   camera (power off), `rpicam-hello --list-cameras`.

5. **2026-12-15:** `apt full-upgrade`, `apt install imx500-all python3-serial git` done. AI Camera connected (short
   ribbon, CAM/DISP 0): `rpicam-hello --list-cameras` → `0 : imx500 [4056x3040 10-bit RGGB]`, modes 2028×1520 @ 30 fps and
   4056×3040 @ 10 fps. Repo cloned on the Pi (`git clone https://github.com/cmcuna/facetracker_01.git`, personal access
   token, `credential.helper store`) into `~/facetracker_01`. Step 1 `save_snapshot.py` run: user reports everything
   working. Photos come to the Mac with `rsync -av "kuna@facetracker.local:facetracker_01/Output/snapshots/"
   ~/Desktop/facetracker_snapshots/` (copies only new ones). **Next: step 2, servos** (Arkare check → upload
   `pico_servo` → wire → `servo_test.py`).

## Inventory (taken 2026-12-14)

| # | Part | Status |
|---|---|---|
| 1 | Raspberry Pi 5 | ✅ have |
| 2 | microSD card with Raspberry Pi OS | ✅ have (bought and written 2026-12-14) |
| 3 | Official Pi 27 W USB-C supply | ✅ have (arrived 2026-12-14) |
| 4 | Pi 5 Active Cooler | ✅ have |
| 5 | Raspberry Pi AI Camera (IMX500) | ✅ have |
| 6 | Camera ribbon that came with the camera | ✅ have |
| 7 | Longer camera ribbon (~300–500 mm) | ✅ have |
| 8 | Pico 2 for the servos | ✅ have (confirm: headers soldered? same Pico as the mic project?) |
| 9 | Micro-USB data cable (Pico → Pi) | ✅ have |
| 10 | Pan/tilt bracket kit | ✅ have |
| 11 | 2× MG90S servos | ✅ have |
| 12 | Servo extension leads (12-pack) | ✅ have |
| 13 | Arkare 5 V 3 A adapter + screw-terminal tip | ✅ have (arrived 2026-12-14) |
| 14 | Anker 10 ft power strip | ✅ have |
| 15 | Breadboard with power rails | ✅ have |
| 16 | Male–male jumper wires | ✅ have |
| 17 | Capacitor 470–1000 µF, ≥ 10 V | ✅ have |
| 18 | AA NiMH cells + charger, 4×AA holders | ✅ have (battery follow-up only) |
| 19 | M2 screws/standoffs or zip ties | ✅ have |
| 20 | Heavy base or clamp for the bracket | ✅ have |
| 21 | Multimeter | ✅ have |
| 22 | Small screwdrivers (Phillips #0/#00, ~2 mm flat) | ❓ not sure: check the bracket kit, or get a precision set |

**Correction (2026-12-14):** earlier notes said the Pi 5 was "set up", but there's **no microSD card yet**, so the
Pi has no operating system. First job: microSD + Raspberry Pi Imager on the Mac (see "Pi 5 setup").

## How the parts split the work

```
AI Camera (IMX500 chip runs the pose model) ──ribbon──► Pi 5: face_track.py
                                                     (face position → new pan/tilt angles)
                                                          │ USB cable, text "92.5 80.0\n"
                                                          ▼
                                     Pico 2: pico_servo (smooth moves, 100 updates/s)
                                                          │ servo pulses (GP20, GP21)
                                                          ▼
                                                pan servo + tilt servo (camera on top)
```

- **Pi 5 = brains:** vision (and later audio). It decides *where* to point.
- **Pico 2 = muscles:** makes the servo pulses and moves toward each target at most 200°/s, so motion stays smooth
  even when the Pi is busy or sends jumpy commands. User's choice: it scales well (the Pi can do more later).
- **AI Camera:** its own chip runs the neural network, so the Pi's CPU stays free.

**Face finding:** the stock IMX500 models have no face-only model, so `face_track.py` uses the **pose model**
(HigherHRNet, COCO 17 keypoints) and averages the visible **nose, eyes and ears** (keypoints 0–4) of the most
confident person.

**Control:** error = face position − 0.5 (fraction of the frame). If it's outside the `DEADBAND` (3%), the angle changes
by error × field of view × `GAIN` (0.25), e.g. face 20% right of centre → 0.2 × 66° × 0.25 = 3.3° per frame.

## Files

| File | Runs on | What it does | Saves to |
|---|---|---|---|
| `save_snapshot.py` | Pi 5 | **Step 1:** camera check, takes one photo | `Output/snapshots/snapshot_<date_time>.jpg` |
| `servo_test.py` | Pi 5 (Pico plugged in) | **Step 2:** centres the servos, sweeps pan then tilt ±30°, asks the Pico for its angles | nothing |
| `face_track.py` | Pi 5 | **Step 3** (`USE_SERVOS = False`): prints the face position. **Step 4** (`True`): tracks with the servos | nothing |
| `pico_servo/` | Pico 2 | PlatformIO project (`src/main.cpp`). Reads `"<pan> <tilt>\n"` lines, `"?"` replies with current/target angles | – |

Settings are at the top of each file. Scripts save relative to their own folder, so they can run from anywhere.
In `face_track.py`, if the camera turns **away** from your face, flip `PAN_DIRECTION` / `TILT_DIRECTION`. If it wobbles,
lower `GAIN`; if it's slow, raise it.

## Wiring

**Picture:** `docs/wiring_diagram.svg` (opens in a browser or VS Code). Pico GND used in it: **pin 28** (next to GP21).
Servo power in the diagram: the **Arkare 5 V 3 A** barrel adapter + its DC-jack screw terminal (user is ordering it).

**Pico 2 ↔ servos:** pins chosen to avoid the mic (GP10–12) and amp (GP13–18) pins from `pico2-test`.

| Servo wire | Connects to |
|---|---|
| Pan signal (orange/yellow) | Pico **GP20, physical pin 26** |
| Tilt signal (orange/yellow) | Pico **GP21, physical pin 27** |
| Both red (+) | **separate 5 V supply +** (5 V **≥ 2 A** adapter, or 4×AA; two MG90S can pull ~1.5 A together) |
| Both brown/black (−) | **5 V supply −** and a **Pico GND** (shared ground is required) |

**Don't power the servos from the Pico's 3V3 or the Pi's 5 V pin:** a moving or stalled servo can pull ~0.5–1 A, which
resets the Pico or Pi. Hobby servos are rated 4.8–6 V.

**Pico ↔ Pi 5:** USB cable into any Pi USB port. It shows up as `/dev/ttyACM0`. **AI Camera ↔ Pi 5:** the ribbon cable
into a camera connector (CAM/DISP 0 or 1).

## Workflow (user's choice: Mac + GitHub)

1. Edit on the Mac in the VS Code workspace, then `git add -A`, `git commit -m "..."`, `git push`.
2. On the Pi: `cd ~/Facetracker_01 && git pull`, then run the script.
3. **Pico program:** build and upload from the Mac (PlatformIO, `pico_servo` folder), then move the Pico's USB cable to the Pi.
   The Pico remembers its program.

## Pi 5 setup (one time)

**0. Make the microSD card (on the Mac):** install **Raspberry Pi Imager** (raspberrypi.com/software), insert the card
(Mac SD slot or a USB card reader), choose **Raspberry Pi 5** → **Raspberry Pi OS (64-bit)** → the card. In the
customisation settings set: hostname (e.g. `facetracker`), username + password, Wi-Fi, and **enable SSH**. Write,
put the card in the Pi, power on (first boot takes a few minutes), then from the Mac: `ssh <user>@facetracker.local`.

**1. Then on the Pi:**

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y imx500-all python3-serial    # AI Camera firmware + models, and serial for the Pico
sudo reboot
rpicam-hello --list-cameras                      # should list the imx500
git clone https://github.com/cmcuna/facetracker_01.git   # private repo: needs a GitHub login/token on the Pi
```

`picamera2` comes with Raspberry Pi OS. Use the system Python (`python3`). If a `.venv` is ever needed, create it with
`--system-site-packages` so it can still see `picamera2`. The first run of the pose model uploads it to the camera,
which can take a minute or two (progress bar).

## Steps to bring it up

1. `save_snapshot.py`: open the photo, so you know the camera works and which way is up.
2. Upload `pico_servo` to the Pico, wire the servos, plug the Pico into the Pi, run `servo_test.py`. Check pan goes
   left/right, tilt up/down, nothing hits an end stop (adjust `PAN_MIN/MAX`, `TILT_MIN/MAX` in **both** files if so).
3. `face_track.py` with `USE_SERVOS = False`: move your face left/right/up/down and watch x/y change (0.5 = centre).
4. `USE_SERVOS = True`: tracking. Tune directions, then `GAIN`.

The RIGOL scope (`MSO5204_Oscope`) can check the servo pulses on GP20/GP21: 50 Hz, 0.5–2.4 ms wide.

## Ideas for later

- **Battery configuration (follow-up, only after everything works on the bench adapter):** swap the Arkare 5 V 3 A
  adapter for a **4×AA NiMH pack** (HIVEVOLT 2800 mAh cells + charger, VWEICYY 4×AA holder with leads; ordered
  2026-12-13). 4 × 1.2 V = **4.8 V**, ideal for MG90S, ~7–10 h of tracking. Red lead → +5 V rail, black → GND rail;
  the holder has no switch. **Never connect the battery pack and the adapter to the rails at the same time.** The Pi 5
  would still need its own supply (a USB-C PD power bank, 5 V ≥ 3 A, for a fully portable build).
- Not needed: a PCA9685 servo driver board (the Pico already makes the servo pulses). Only if many servos are added later.

- Return to centre slowly after no face for a few seconds.
- Track a chosen person when several are in view; show a live preview window with the face marked.
- Audio on the Pi (the user mentioned vision **and audio**), e.g. turn toward a voice, or reuse the INMP441 / speaker work.

## Related projects

- `pico2-test` (`/Users/cmcuna/Documents/PlatformIO/Projects/pico2-test`): the Pico 2 + INMP441 mic and the planned
  speaker / sound-cancelling work. Same board and PlatformIO settings as `pico_servo`.
- `MSO5204_Oscope` (`/Users/cmcuna/Documents/Repos_GitHub/MSO5204_Oscope`): scope scripts.
- All three are in the VS Code workspace `MSO5204_Oscope/MSO5204_Oscope.code-workspace`.
