#!/usr/bin/env python3
# Step 3 + 4: find a face with the AI Camera and point the camera at it.
#
# How it works:
#   1. The AI Camera's own chip (IMX500) runs a pose model (HigherHRNet) on every frame and finds
#      body "keypoints" (nose, eyes, ears, shoulders...). The Pi just reads the results.
#   2. The face position = the average of the visible nose/eye/ear points, as fractions of the frame
#      (0.0 = left/top edge, 0.5 = centre, 1.0 = right/bottom edge).
#   3. How far the face is from the centre (the "error") is turned into a small angle change (the target),
#      and the servos take one smooth step toward it per frame, through the PCA9685 (see servos.py).
#
# USE_SERVOS = False only prints the face position (good first test, servos don't move).
# Run on the Pi 5. Saves nothing.

import numpy as np
from picamera2 import Picamera2
from picamera2.devices.imx500 import IMX500
from picamera2.devices.imx500.postprocess_highernet import postprocess_higherhrnet
import servos                       # settings + PCA9685 driver (only talks to the board if USE_SERVOS)

# ---- Settings ----
USE_SERVOS = True         # False = just print where the face is
TRACK_PAN = True          # follow left/right (turn off to test one axis at a time)
TRACK_TILT = True         # follow up/down (turn off to test one axis at a time)
SHOW_VIEW = True          # live view: camera picture at http://facetracker.local:8000 (debug only)
MODEL = "/usr/share/imx500-models/imx500_network_higherhrnet_coco.rpk"
SCORE_MIN = 0.3           # ignore people/keypoints the model is less sure about

H_FOV = 66.0              # AI Camera field of view, degrees (about 66 wide x 52 tall)
V_FOV = 52.0
GAIN = 0.15               # how much of the error to correct per frame (bigger = faster, but may wobble)
DEADBAND = 0.05           # don't move if the face is this close to centre (5% of the frame)
PAN_DIRECTION = -1        # flip to 1 if the camera turns AWAY from your face left/right
TILT_DIRECTION = 1        # flip to -1 if it turns away up/down
# Servo channels, angle limits and top speed are in servos.py
# ------------------

INPUT_H, INPUT_W = 480, 640          # keypoints come back in this size
FACE_POINTS = [0, 1, 2, 3, 4]        # COCO keypoints: nose, left eye, right eye, left ear, right ear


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

    if SHOW_VIEW:                                # live view
        import live_view                         # live view
        live_view.start()                        # live view

    if USE_SERVOS:
        servos.setup()
        servos.set_angle(servos.PAN_CHANNEL, 90.0)
        servos.set_angle(servos.TILT_CHANNEL, 90.0)
    pan = tilt = 90.0                            # where the servos are now
    target_pan = target_tilt = 90.0              # where we want them

    print("Tracking. Press Ctrl+C to stop.")
    while True:
        request = picam2.capture_request()       # waits for the next frame (picture + model results)
        metadata = request.get_metadata()
        picture = request.make_array("main") if SHOW_VIEW else None   # live view
        request.release()
        face = find_face(imx500, metadata)
        if SHOW_VIEW:                            # live view
            live_view.show(picture, face, pan, tilt)   # live view
        if face is None:
            if USE_SERVOS:                       # finish the last move smoothly, then hold
                pan, tilt = servos.move_toward(pan, tilt, target_pan, target_tilt)
            print("no face" + " " * 60, end="\r")
            continue

        x, y, score = face
        error_x = x - 0.5                        # + = face is right of centre
        error_y = y - 0.5                        # + = face is below centre
        if TRACK_PAN and abs(error_x) > DEADBAND:
            target_pan = pan + PAN_DIRECTION * error_x * H_FOV * GAIN
        if TRACK_TILT and abs(error_y) > DEADBAND:
            target_tilt = tilt + TILT_DIRECTION * error_y * V_FOV * GAIN

        if USE_SERVOS:
            pan, tilt = servos.move_toward(pan, tilt, target_pan, target_tilt)   # one smooth step
        else:
            # Servos off: the camera can't move, so don't add up corrections frame after frame
            # (that ran away to pan 798). Show where the FIRST move from 90/90 would aim instead.
            target_pan, target_tilt = servos.limit(target_pan, target_tilt)
            pan, tilt = 90.0, 90.0

        print("face x %.2f y %.2f (score %.2f)  ->  aim pan %5.1f tilt %5.1f   "
              % (x, y, score, target_pan, target_tilt), end="\r")

except KeyboardInterrupt:
    print("\nStopped.")
except Exception as e:
    print("\nError:", e)
