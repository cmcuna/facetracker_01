#!/usr/bin/env python3
# Step 3 + 4: find a face with the AI Camera and point the camera at it.
#
# How it works:
#   1. The AI Camera's own chip (IMX500) runs a pose model (HigherHRNet) on every frame and finds
#      body "keypoints" (nose, eyes, ears, shoulders...). The Pi just reads the results.
#   2. The face position = the average of the visible nose/eye/ear points, as fractions of the frame
#      (0.0 = left/top edge, 0.5 = centre, 1.0 = right/bottom edge).
#   3. How far the face is from the centre (the "error") is turned into a small angle change,
#      and the new pan/tilt angles are sent to the Pico, which moves the servos smoothly.
#
# USE_SERVOS = False only prints the face position (good first test, servos don't move).
# Run on the Pi 5. Saves nothing.

import glob
import time
import numpy as np
from picamera2 import Picamera2
from picamera2.devices.imx500 import IMX500
from picamera2.devices.imx500.postprocess_highernet import postprocess_higherhrnet

# ---- Settings ----
USE_SERVOS = False        # False = just print where the face is
MODEL = "/usr/share/imx500-models/imx500_network_higherhrnet_coco.rpk"
SCORE_MIN = 0.3           # ignore people/keypoints the model is less sure about
PORT = ""                 # "" = find the Pico automatically (/dev/ttyACM*)

H_FOV = 66.0              # AI Camera field of view, degrees (about 66 wide x 52 tall)
V_FOV = 52.0
GAIN = 0.25               # how much of the error to correct per frame (bigger = faster, but may wobble)
DEADBAND = 0.03           # don't move if the face is this close to centre (3% of the frame)
PAN_DIRECTION = -1        # flip to 1 if the camera turns AWAY from your face left/right
TILT_DIRECTION = 1        # flip to -1 if it turns away up/down
PAN_START, TILT_START = 90.0, 90.0
PAN_MIN, PAN_MAX = 10.0, 170.0      # same limits as the Pico
TILT_MIN, TILT_MAX = 30.0, 150.0
# ------------------

INPUT_H, INPUT_W = 480, 640          # keypoints come back in this size
FACE_POINTS = [0, 1, 2, 3, 4]        # COCO keypoints: nose, left eye, right eye, left ear, right ear


def open_pico():
    import serial
    port = PORT or (sorted(glob.glob("/dev/ttyACM*")) or [None])[0]
    if port is None:
        raise RuntimeError("No Pico found (no /dev/ttyACM*). Is it plugged in and running pico_servo?")
    print("Pico on", port)
    ser = serial.Serial(port, 115200, timeout=1)
    time.sleep(2)
    return ser


def find_face(imx500, metadata):
    """Return (x, y, score) of the most confident face as fractions of the frame, or None."""
    outputs = imx500.get_outputs(metadata=metadata, add_batch=True)
    if outputs is None:
        return None
    keypoints, scores, boxes = postprocess_higherhrnet(outputs=outputs,
                                                       img_size=(INPUT_H, INPUT_W),
                                                       img_w_pad=(0, 0), img_h_pad=(0, 0),
                                                       detection_threshold=SCORE_MIN,
                                                       network_postprocess=True)
    if scores is None or len(scores) == 0:
        return None
    people = np.reshape(np.stack(keypoints, axis=0), (len(scores), 17, 3))   # (person, point, x/y/score)
    best = int(np.argmax(scores))
    face = people[best][FACE_POINTS]
    seen = face[face[:, 2] >= SCORE_MIN]
    if len(seen) == 0:
        return None
    x = float(np.mean(seen[:, 0])) / INPUT_W
    y = float(np.mean(seen[:, 1])) / INPUT_H
    return x, y, float(scores[best])


try:
    imx500 = IMX500(MODEL)                       # must be created before Picamera2
    picam2 = Picamera2(imx500.camera_num)
    config = picam2.create_preview_configuration(
        controls={"FrameRate": imx500.network_intrinsics.inference_rate}, buffer_count=12)
    print("Loading the model onto the camera (first time can take a minute)...")
    imx500.show_network_fw_progress_bar()
    picam2.start(config)
    imx500.set_auto_aspect_ratio()

    ser = open_pico() if USE_SERVOS else None
    pan, tilt = PAN_START, TILT_START
    if ser:
        ser.write(("%.1f %.1f\n" % (pan, tilt)).encode())

    print("Tracking. Press Ctrl+C to stop.")
    while True:
        metadata = picam2.capture_metadata()     # waits for the next frame's results
        face = find_face(imx500, metadata)
        if face is None:
            print("no face", end="\r")
            continue

        x, y, score = face
        error_x = x - 0.5                        # + = face is right of centre
        error_y = y - 0.5                        # + = face is below centre
        if abs(error_x) > DEADBAND:
            pan += PAN_DIRECTION * error_x * H_FOV * GAIN
        if abs(error_y) > DEADBAND:
            tilt += TILT_DIRECTION * error_y * V_FOV * GAIN
        pan = min(max(pan, PAN_MIN), PAN_MAX)
        tilt = min(max(tilt, TILT_MIN), TILT_MAX)

        print("face x %.2f y %.2f (score %.2f)  ->  pan %5.1f tilt %5.1f   "
              % (x, y, score, pan, tilt), end="\r")
        if ser:
            ser.write(("%.1f %.1f\n" % (pan, tilt)).encode())

except KeyboardInterrupt:
    print("\nStopped.")
except Exception as e:
    print("\nError:", e)
