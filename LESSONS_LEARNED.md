# Lessons learned: Facetracker_01

What went wrong, what surprised us, and what to do next time. Newest at the bottom of each section.
Each entry: **what happened → why → what to do.**

## Carried over from the other projects (MSO5204_Oscope, pico2-test)

- **Scripts that save files should save next to themselves, not in the current folder.** In the earlier projects,
  `Output/` was relative to wherever the terminal was, so running a script from the wrong folder scattered files.
  → The scripts here build their paths from the script's own location, so they can run from anywhere.
- **Loose or floating wires cause strange, intermittent faults.** In `pico2-test`, a floating mic L/R pin gave zeros,
  then a bad contact gave random glitches. → Check every ground and plug first when something acts odd, and keep
  a shared ground between the Pico and anything it signals to (here: the servo supply).
- **Don't flood a device with commands.** The RIGOL scope froze after rapid-fire queries. → The Pi sends at most one
  angle line per camera frame, and the Pico only replies when asked (`?`).
- **Some settings must match on both ends.** The serial speed (115200) and the angle limits are set in both the Pico
  program and the Python scripts. → If you change one, change the other.
- **Excel rounds data when it saves a CSV.** → Never save over raw data in Excel; use Save As .xlsx.

## Design decisions (and why)

- **(Superseded 2026-12-15, see below) Pico 2 drives the servos instead of the Pi (2026-12-12).** The Pi can pause (camera, other programs), and servo
  pulses must be steady. The Pico makes the pulses and smooths every move (max 200°/s), so a late or jumpy command
  from the Pi never jerks the camera. It also leaves the Pi free for audio later.
- **Changed: PCA9685 instead of the Pico 2 for the servos (2026-12-15).** Simpler: one program instead of two, servos
  plug straight into the board, and power goes into its V+ terminal. The Pico's smoothing advantage was smaller than
  first thought, because the PCA9685 also holds pulses steady by itself; smoothing moved into `servos.py`.
  → Before adding a second microcontroller, check whether a dedicated chip/board (like the PCA9685) already does the job.
  Keep shared settings in one file (`servos.py`) so they can't drift apart.
- **Servos get their own 5 V supply.** A moving or stalled servo can pull ~0.5–1 A, enough to reset a Pico or a Pi.
- **Pose model instead of a face model.** The AI Camera's stock models have no face-only detector; the pose model's
  nose, eye and ear points give a face position, and it runs on the camera's own chip.

- **Servo power: 9 V battery ruled out, 5 V 1 A adapter for now (2026-12-12).** A 9 V battery is too high for MG90S
  (4.8–6 V) and can't supply ~1.5 A bursts. The Apple 5 V 1 A adapter works for gentle testing; get 5 V ≥ 2 A for real use.
  → Always check a supply's **voltage** (must match the part) **and current** (must cover the peak), not just one.

- **Missing microSD card, found at inventory (2026-12-14).** The project notes said the Pi 5 was "set up" (from a
  multiple-choice answer at the start), so the microSD card was never on a parts list. At inventory it turned out
  there was no card, so no operating system. → **Verify, don't assume:** before ordering, take a physical inventory
  of every part (including "obvious" ones like storage, cables and power), and confirm a device is really working
  (e.g. SSH into the Pi) before marking it "set up".

## Problems hit and fixes

- **SSH "Connection refused" on first boot (2026-12-14).** The Pi was on Wi-Fi (ping worked, `facetracker.local`
  resolved) but port 22 stayed closed: "Enable SSH" sits on a separate tab in Imager and hadn't been ticked.
  → Fix: unplug, put the card in the Mac, `touch /Volumes/bootfs/ssh`, eject, boot. This works on trixie. Next time,
  check every tab in Imager's settings before writing.

## Things that looked odd but were fine

- **`i2cdetect -y 1` shows both 40 and 70 (2026-12-16).** 40 is the PCA9685. 70 is the same board's "All Call" address
  (lets one command reach several boards). Every PCA9685 answers there; it's not a second device and needs no action.
- **Test servos with no horns first (2026-12-16).** A bare servo can't hit anything, so the first `servo_test.py` run is
  risk-free. Then centre them (`python3 servos.py`) and fit the horns pointing straight ahead, so 90° really is "middle".
- **"SG90 & MG90S compatible" bracket kits still need fitting work (2026-12-17).** The kit's horns are SG90-sized and
  didn't fit the MG90S shafts (micro servos have no standard spline). Fix: use the MG90S's own horns, trimmed a little at
  a time to fit the kit's recesses (superglue the edge if loose; spare horns are cheap). The kit is the Adafruit-style
  mini pan-tilt: pan servo **upside down** (shaft into the horn in the base), tilt servo **on the camera plate**. Photo
  guide: https://learn.adafruit.com/mini-pan-tilt-kit-assembly
- **`face_track.py` failed with `No module named 'cv2'` (2026-12-18).** `imx500-all` doesn't install what picamera2's
  pose post-processing imports. Fix: `sudo apt install -y python3-opencv python3-munkres` (now in the Pi setup list).
- **Servo plugs swapped (2026-12-19).** In the bracket the two servo cables look identical; pan commands tilted the
  camera. Test one axis at a time (`TRACK_PAN` / `TRACK_TILT` in `face_track.py`) so a swap is obvious, and label the
  cables (tape: "PAN ch0", "TILT ch1").
- **Camera aim matters before tuning (2026-12-19).** At 90/90 the low camera pointed at the chest, the face was cut off at
  the top edge, detections were rough and tracking overshot to the ceiling. `save_pose_check.py` showed the maths was
  fine. Frame head + shoulders mid-picture at 90/90 first.
