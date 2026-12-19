# Facetracker_01: Raspberry Pi 5 + AI Camera face tracking with pan/tilt servos

Goal: the camera finds a face and two servos turn it so the face stays in the middle of the picture.

## Current status (2026-12-19)

**✅ Face tracking works (steps 1–4).** Camera, PCA9685 + servos, bracket and `face_track.py` all run on the Pi; the
camera follows a face smoothly on pan and tilt. **Next:** tuning (`GAIN`, `DEADBAND`, `MAX_STEP`) with simple checks,
ideally over VS Code Remote-SSH. Then ideas for later (start on boot, battery config).

**GitHub:** private repo `https://github.com/cmcuna/facetracker_01` (branch `main`). Push after each significant update.
**Lessons learned:** `LESSONS_LEARNED.md` collects what went wrong or surprised us, and what to do next time. Add to it
as the project goes.

## What is being built

A pan/tilt face tracker:
- **Raspberry Pi 5** with a **Raspberry Pi AI Camera** (IMX500) does the vision: it finds a face in each frame and
  works out how far it is from the centre.
- A **PCA9685 servo driver board**, connected to the Pi's I2C pins, drives **two hobby servos** (pan = left/right,
  tilt = up/down) on a **pan/tilt bracket** with the camera on top, so the face stays centred. (Until 2026-12-15 the plan
  used a Pico 2 for this; see the progress log.)
- Built in small steps, each with its own script: camera check → servo check → face position only → full tracking.
- Later, possibly audio on the Pi (e.g. turn toward a voice), reusing ideas from `pico2-test`.

**Hardware the user has (2026-12-12):** Pi 5 (set up 2026-12-14: Raspberry Pi OS trixie, `facetracker.local`), Raspberry Pi AI Camera, servos + pan/tilt
bracket, a PCA9685 board (HUAREW 16-channel) and a Pico 2 (no longer needed here). **Bracket: "Pan-Tilt Servo Bracket Kit for SG90 & MG90S Micro Servos" (×1), with two micro
servos: **both MG90S** (metal gears; confirmed 2026-12-12).** MG90S: ~4.8–6 V, can pull ~0.7 A each when stalled. `PULSE_MIN_US = 500` /
`PULSE_MAX_US = 2400` (in `servos.py`) suit both; if a servo buzzes at the ends, narrow them (e.g. 600–2300).
**Servo supply:** the **Arkare 5 V 3 A** adapter (arrived 2026-12-14) into the PCA9685's **V+ screw terminal**. The Apple
5 V 1 A cube is only for gentle tests; the user's 9 V battery is **not** usable (too much voltage, too little current).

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
   ~/Desktop/facetracker_snapshots/` (copies only new ones).

6. **2026-12-15:** **Design change: PCA9685 instead of the Pico 2** for the servos (user has the board; wanted it if it
   keeps the design simpler without hurting tracking). Why it's simpler: one program (Python on the Pi) instead of two,
   servos plug straight into the board's headers with power on its V+ terminal (no breadboard splitting), and the
   mic project's Pico stays untouched. Tracking is unchanged: the PCA9685 holds the pulses steady by itself, and
   `servos.move_toward()` limits speed to `MAX_STEP` (6° per frame ≈ 180°/s), like the Pico did. New `servos.py`
   (shared settings + tiny PCA9685 driver over `smbus`), rewrote `servo_test.py`, switched `face_track.py`; simulated
   on the Mac with a fake I2C bus (sweep OK, 50 Hz prescale 121, centre = 296 ticks). `pico_servo/` kept as the
   unused alternative. **Next: step 2** (enable I2C, `i2cdetect -y 1` → 40, wire, `servo_test.py`).
7. **2026-12-16:** **Step 2 works on the hardware.** Installed `i2c-tools python3-smbus`, enabled I2C, wired Pi pins
   1/3/5/6 to the PCA9685 with female–female jumpers. `i2cdetect -y 1` showed **40** (the board) and **70** (the
   PCA9685's "All Call" address, normal, unused). Arkare 5 V on the V+ terminal, pan on channel 0, tilt on channel 1:
   `servo_test.py` moved both servos (bare, no horns or bracket yet). **Next:** `python3 servos.py` to centre at 90°,
   fit horns straight ahead, assemble the bracket + camera, re-run `servo_test.py` for directions/end stops.
8. **2026-12-17:** Assembled the pan/tilt bracket (Adafruit-style mini pan-tilt kit; photo guide
   https://learn.adafruit.com/mini-pan-tilt-kit-assembly). The kit's SG90 horns didn't fit the MG90S shafts, so we used the
   MG90S's own horns, trimmed to fit. Both horns on. Redrew `docs/pan_tilt_assembly.svg` to match the kit (pan servo
   upside down, tilt servo on the camera plate). **Next:** check 90° = straight/level, `servo_test.py`, mount camera.
9. **2026-12-18:** 90° check and `servo_test.py` passed with the bracket built. Camera mounted on the plate, ribbon routed
   below/behind; snapshot OK. Step 3: `face_track.py` needed `python3-opencv python3-munkres`; then it ran and **x grows
   when the user moves to their left** (image not mirrored). Fixed a print-only-mode bug: with the servos off the
   pan/tilt numbers added up every frame and ran away (pan 798, tilt −2372); now it shows the first aim from 90/90,
   clamped to the limits. Person score reads low (~0.07): normal, it's averaged over all 17 body points and only the
   head is in view. **Next:** re-run step 3 checks, then step 4 (`USE_SERVOS = True`).
10. **2026-12-19:** Step 4 first try: from centre the head ran **far right, then all the way up (ceiling)**. Suspect the
   face position, not just the directions: step 3 read y 0.05 (top of frame) with the user in front. Added
   `save_pose_check.py` (one photo per run, no prompts, with the model's keypoints drawn + printed, saved to `Output/snapshots/` so the usual rsync gets it) and set
   `USE_SERVOS = False` again until the position is confirmed. **Next:** run it, look at the photos.
   Result: the keypoints and red circle land on the face, so **the position maths is right**. The real cause: at 90/90
   the camera points at the user's chest (camera low and close), so the face sat cut off at the top edge, detections
   were rough, tracking overshot and lost the face at the ceiling. Changes: camera to be raised / user sits back so
   head + shoulders are mid-frame at 90/90; `face_track.py` got `TRACK_PAN` / `TRACK_TILT` switches (test one axis at a
   time, pan first) and `GAIN` 0.25 → 0.1.
   Pan-only test: the camera tilted instead, so the **servo plugs were swapped** on the PCA9685; user swapped them (base
   servo → ch 0, camera-plate servo → ch 1). Then **pan tracked correctly** (`PAN_DIRECTION = -1` is right). Turned
   `TRACK_TILT` on for the tilt test.
11. **2026-12-19:** ✅ **Face tracking works on both axes** (`TILT_DIRECTION = 1` is right). User: "pretty smooth".
   Settings at this point: `GAIN 0.1`, `DEADBAND 0.03`, `MAX_STEP 6`, `PAN_DIRECTION -1`, `TILT_DIRECTION 1`.
   **Next:** tuning (settle / step / speed checks), and switch to VS Code Remote-SSH for it.
12. **2026-12-19:** Added `live_view.py` (user wanted to see what the camera sees; debug only, to be removed from the final
   code): `SHOW_VIEW = True` in `face_track.py` streams the picture as MJPEG to http://facetracker.local:8000 (stdlib
   web server + OpenCV JPEG). `face_track.py` now uses `capture_request()` so it gets the picture with the results.
13. **2026-12-19:** First tuning (user's choice, all at once): `GAIN` 0.1 → 0.15, `DEADBAND` 0.03 → 0.05,
   `MAX_STEP` 6 → 8 (in `servos.py`, also speeds up `servo_test.py`). If it now overshoots/wobbles, lower `GAIN` first.
   **Result: "works very good". User's decision: keep these settings for now.** The user also likes the live view at
   http://facetracker.local:8000; it stays on (`SHOW_VIEW = True`) until they decide to remove it.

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
| 8 | ~~Pico 2 for the servos~~ | not needed since the PCA9685 switch (2026-12-15) |
| 8b | **PCA9685 16-channel servo driver (HUAREW)** | ✅ have: drives the servos |
| 9 | ~~Micro-USB data cable (Pico → Pi)~~ | not needed since the PCA9685 switch |
| 10 | Pan/tilt bracket kit | ✅ have |
| 11 | 2× MG90S servos | ✅ have |
| 12 | Servo extension leads (12-pack) | ✅ have |
| 13 | Arkare 5 V 3 A adapter + screw-terminal tip | ✅ have (arrived 2026-12-14) |
| 14 | Anker 10 ft power strip | ✅ have |
| 15 | Breadboard with power rails | ✅ have (not needed with the PCA9685) |
| 16 | Jumper wires (**female–female** for Pi pins → PCA9685 pins) | ✅ have male–male; check for female–female |
| 17 | Capacitor 470–1000 µF, ≥ 10 V | ✅ have (spare: most PCA9685 boards have one fitted) |
| 18 | AA NiMH cells + charger, 4×AA holders | ✅ have (battery follow-up only) |
| 19 | M2 screws/standoffs or zip ties | ✅ have |
| 20 | Heavy base or clamp for the bracket | ✅ have |
| 21 | Multimeter | ✅ have |
| 22 | Small screwdrivers (Phillips #0/#00, ~2 mm flat) | ❓ not sure: check the bracket kit, or get a precision set |

**Correction (2026-12-14):** earlier notes said the Pi 5 was "set up", but there's **no microSD card yet**, so the
Pi has no operating system. First job: microSD + Raspberry Pi Imager on the Mac (see "Pi 5 setup").

## How the parts split the work

```
AI Camera (IMX500 chip runs the pose model) ──ribbon──► Pi 5: face_track.py (+ servos.py)
                                                     (face position → new pan/tilt angles, smooth steps)
                                                          │ I2C: 2 wires (SDA, SCL) + 3.3 V + GND
                                                          ▼
                                         PCA9685 board (repeats each pulse 50×/s by itself)
                                                          │ channel 0 = pan, channel 1 = tilt
                                                          ▼
                                                pan servo + tilt servo (camera on top)
                                   servo power: Arkare 5 V 3 A → PCA9685 V+ screw terminal
```

- **Pi 5 = brains:** vision (and later audio). It decides *where* to point, and takes one smooth step per frame.
- **PCA9685 = muscles' timing:** turns "channel 0 → 1450 µs" into a steady 50 Hz servo signal, without the Pi's help.
- **AI Camera:** its own chip runs the neural network, so the Pi's CPU stays free.

**Face finding:** the stock IMX500 models have no face-only model, so `face_track.py` uses the **pose model**
(HigherHRNet, COCO 17 keypoints) and averages the visible **nose, eyes and ears** (keypoints 0–4) of the most
confident person.

**Control:** error = face position − 0.5 (fraction of the frame). If it's outside the `DEADBAND` (3%), the target angle
is the current angle + error × field of view × `GAIN` (0.25), e.g. face 20% right of centre → 0.2 × 66° × 0.25 = 3.3°.
The servos then move toward the target by at most `MAX_STEP` (6°) per frame.

## Files

| File | Runs on | What it does | Saves to |
|---|---|---|---|
| `save_snapshot.py` | Pi 5 | **Step 1:** camera check, takes one photo | `Output/snapshots/snapshot_<date_time>.jpg` |
| `servos.py` | Pi 5 | Shared helper: **all servo settings** (channels, pulse range, angle limits, `MAX_STEP`) and the PCA9685 driver. `python3 servos.py` alone centres both servos | nothing |
| `servo_test.py` | Pi 5 | **Step 2:** centres the servos, sweeps pan then tilt ±30° smoothly | nothing |
| `face_track.py` | Pi 5 | **Step 3** (`USE_SERVOS = False`): prints the face position. **Step 4** (`True`): tracks with the servos. `TRACK_PAN`/`TRACK_TILT` test one axis at a time | nothing |
| `save_pose_check.py` | Pi 5 | Debug: one photo with the model's keypoints + face circle drawn, prints the numbers. Servos not used | `Output/snapshots/pose_check_<date_time>.jpg` |
| `live_view.py` | Pi 5 | **Debug only, remove from the final code:** with `SHOW_VIEW = True` in `face_track.py`, shows the camera picture (face circle, centre cross, pan/tilt) live at **http://facetracker.local:8000** in the Mac's browser. To remove: delete this file and the lines marked `# live view` in `face_track.py` | nothing |
| `pico_servo/` | (Pico 2) | **Not used** since 2026-12-15: the earlier Pico design, kept as an alternative | – |

Settings are at the top of each file; servo settings only in `servos.py`. Scripts save relative to their own folder.
In `face_track.py`, if the camera turns **away** from your face, flip `PAN_DIRECTION` / `TILT_DIRECTION`. If it wobbles,
lower `GAIN`; if it's slow, raise it (or raise `MAX_STEP` in `servos.py`).

## Wiring (PCA9685)

**Pictures:** `docs/wiring_diagram.svg` (wiring) and `docs/pan_tilt_assembly.svg` (how the bracket, servos and camera fit together at 90°). Both open in a browser or VS Code.

**Pi 5 → PCA9685 logic side** (the 6-pin header on the board's short edge; **female–female** jumpers):
| PCA9685 pin | Pi 5 pin |
|---|---|
| VCC | **pin 1, 3.3 V** (powers the chip only, never the servos) |
| GND | **pin 6, GND** |
| SDA | **pin 3, GPIO2 (SDA)** |
| SCL | **pin 5, GPIO3 (SCL)** |
| OE, V+ (on that header) | leave unconnected |

**Servo power:** Arkare 5 V 3 A → its DC-jack screw tip → **PCA9685 green V+ screw terminal**: + to **V+**, − to **GND**.
Measure +5 V on the tip first. **Never** feed the servos from the Pi's 5 V pin.

**Servos:** plug straight into the 3-pin headers: **channel 0 = pan, channel 1 = tilt**, with **brown on GND (black
row), red on V+ (red row), orange on PWM (yellow row)**. Use the extension leads if the cables don't reach.
The ground is shared through the board (its GND connects the Pi, the adapter and the servos), so no extra wire is needed.

## Workflow (user's choice: Mac + GitHub)

1. Edit on the Mac in the VS Code workspace, then `git add -A`, `git commit -m "..."`, `git push`.
2. On the Pi: `cd ~/facetracker_01 && git pull`, then run the script.
3. Copy photos from the Pi to the Mac (run on the Mac): `rsync -av "kuna@facetracker.local:facetracker_01/Output/snapshots/" ~/Desktop/facetracker_snapshots/`

**Workflow improvements:**
- **Now (optional):** run `ssh kuna@facetracker.local` in **VS Code's built-in terminal** (Terminal → New Terminal), split
  it, and rename the tabs **"Pi"** and **"Mac"**. Same as the Mac Terminal app, but next to the code. No workflow change.
- **⏭️ When tuning starts (step 4): switch to VS Code "Remote - SSH"** (user's decision 2026-12-15). Install Microsoft's
  **Remote - SSH** extension → green **><** button (bottom left) → **Connect to Host** → `kuna@facetracker.local` →
  open `~/facetracker_01`. Edit `GAIN`, `DEADBAND`, `MAX_STEP` etc. and rerun immediately, with no push/pull.
  **Rule:** edits are on the Pi's copy, so end every tuning session on the Pi with
  `git add -A && git commit -m "tuning: ..." && git push`, then `git pull` on the Mac before editing there again.
  Trade-offs: a separate VS Code window; a small VS Code Server on the Pi (~200–300 MB RAM, fine on a Pi 5).

## Pi 5 setup (one time)

**0. Make the microSD card (on the Mac):** install **Raspberry Pi Imager** (raspberrypi.com/software), insert the card
(Mac SD slot or a USB card reader), choose **Raspberry Pi 5** → **Raspberry Pi OS (64-bit)** → the card. In the
customisation settings set: hostname (e.g. `facetracker`), username + password, Wi-Fi, and **enable SSH**. Write,
put the card in the Pi, power on (first boot takes a few minutes), then from the Mac: `ssh <user>@facetracker.local`.

**1. Then on the Pi:**

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y imx500-all git              # AI Camera firmware + models (python3-serial was for the old Pico plan)
sudo apt install -y i2c-tools python3-smbus      # for the PCA9685
sudo apt install -y python3-opencv python3-munkres  # needed by the pose model post-processing (face_track.py)
sudo raspi-config nonint do_i2c 0                # turn I2C on (0 = enable)
sudo reboot
rpicam-hello --list-cameras                      # should list the imx500
git clone https://github.com/cmcuna/facetracker_01.git   # private repo: needs a GitHub login/token on the Pi
```

`picamera2` comes with Raspberry Pi OS. Use the system Python (`python3`). If a `.venv` is ever needed, create it with
`--system-site-packages` so it can still see `picamera2`. The first run of the pose model uploads it to the camera,
which can take a minute or two (progress bar).

## Steps to bring it up

1. `save_snapshot.py`: open the photo, so you know the camera works and which way is up.
2. Enable I2C, wire the PCA9685 (Pi pins 1/3/5/6), `i2cdetect -y 1` shows **40**, then the Arkare on V+ and the servos on
   channels 0/1, then `python3 servo_test.py`. Check pan goes left/right, tilt up/down, nothing hits an end stop
   (adjust `PAN_MIN/MAX`, `TILT_MIN/MAX` in `servos.py` if so).
3. `face_track.py` with `USE_SERVOS = False`: move your face left/right/up/down and watch x/y change (0.5 = centre).
4. `USE_SERVOS = True`: tracking. Tune directions, then `GAIN`.

The RIGOL scope (`MSO5204_Oscope`) can check the servo pulses on the PCA9685's PWM pins: ~50 Hz, 0.5–2.4 ms wide
(the board's clock is only ±10% accurate, so the frequency may read 47–55 Hz; that's fine for servos).

## Ideas for later

- **Battery configuration (follow-up, only after everything works on the bench adapter):** swap the Arkare 5 V 3 A
  adapter for a **4×AA NiMH pack** (HIVEVOLT 2800 mAh cells + charger, VWEICYY 4×AA holder with leads; ordered
  2026-12-13). 4 × 1.2 V = **4.8 V**, ideal for MG90S, ~7–10 h of tracking. Red lead → PCA9685 V+, black → GND;
  the holder has no switch. **Never connect the battery pack and the adapter at the same time.** The Pi 5
  would still need its own supply (a USB-C PD power bank, 5 V ≥ 3 A, for a fully portable build).
- The PCA9685 has 14 spare channels: room for more servos (e.g. a second camera axis, or a moving "head").

- Return to centre slowly after no face for a few seconds.
- Track a chosen person when several are in view; show a live preview window with the face marked.
- Audio on the Pi (the user mentioned vision **and audio**), e.g. turn toward a voice, or reuse the INMP441 / speaker work.

## Related projects

- `pico2-test` (`/Users/cmcuna/Documents/PlatformIO/Projects/pico2-test`): the Pico 2 + INMP441 mic and the planned
  speaker / sound-cancelling work. Its Pico is no longer needed by this project.
- `MSO5204_Oscope` (`/Users/cmcuna/Documents/Repos_GitHub/MSO5204_Oscope`): scope scripts.
- All three are in the VS Code workspace `MSO5204_Oscope/MSO5204_Oscope.code-workspace`.
