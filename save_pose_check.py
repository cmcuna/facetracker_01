#!/usr/bin/env python3
# Debug check: is the face position right?
# Takes 3 photos (you sit centred, lean to YOUR left, stand up a little), draws the model's keypoints on
# each one and prints the face x/y. Open the photos: the big circle should be on your face.
# Servos are NOT used. Run on the Pi 5. Saves to Output/pose_check/ next to this script.
#
#   small dots  = all 17 body points the model found (nose, eyes, ears, shoulders...)
#   numbers     = keypoint number (0 nose, 1-2 eyes, 3-4 ears, 5-6 shoulders)
#   big circle  = the face position face_track.py uses (average of points 0-4)

import os
from datetime import datetime
import numpy as np
import cv2
from picamera2 import Picamera2
from picamera2.devices.imx500 import IMX500
from picamera2.devices.imx500.postprocess_highernet import postprocess_higherhrnet

# ---- Settings ----
MODEL = "/usr/share/imx500-models/imx500_network_higherhrnet_coco.rpk"
SCORE_MIN = 0.3
OUTPUT_FOLDER = "Output/pose_check"
POSES = ["sit centred, looking at the camera", "lean to YOUR left", "stand up a little (face higher)"]
# ------------------

INPUT_H, INPUT_W = 480, 640
FACE_POINTS = [0, 1, 2, 3, 4]

here = os.path.dirname(os.path.abspath(__file__))
folder = os.path.join(here, OUTPUT_FOLDER)
os.makedirs(folder, exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

try:
    imx500 = IMX500(MODEL)
    picam2 = Picamera2(imx500.camera_num)
    config = picam2.create_preview_configuration(
        controls={"FrameRate": imx500.network_intrinsics.inference_rate}, buffer_count=12)
    print("Loading the model onto the camera...")
    imx500.show_network_fw_progress_bar()
    picam2.start(config)
    imx500.set_auto_aspect_ratio()

    for number, pose in enumerate(POSES, start=1):
        input("\nPose %d: %s. Press Enter when ready..." % (number, pose))

        # Try a few frames until the model reports a person
        for attempt in range(30):
            request = picam2.capture_request()
            image = request.make_array("main")          # 480 x 640 picture the keypoints refer to
            metadata = request.get_metadata()
            request.release()
            outputs = imx500.get_outputs(metadata=metadata, add_batch=True)
            if outputs is None:
                continue
            keypoints, scores, boxes = postprocess_higherhrnet(outputs=outputs,
                                                               img_size=(INPUT_H, INPUT_W),
                                                               img_w_pad=(0, 0), img_h_pad=(0, 0),
                                                               detection_threshold=SCORE_MIN,
                                                               network_postprocess=True)
            if scores is not None and len(scores) > 0:
                break
        else:
            print("No person found in 30 frames. Is your face and shoulders in view, and the room lit?")
            continue

        picture = cv2.cvtColor(image, cv2.COLOR_RGBA2BGR)
        h, w = picture.shape[:2]
        people = np.reshape(np.stack(keypoints, axis=0), (len(scores), 17, 3))
        best = int(np.argmax(scores))
        person = people[best]

        print("Picture is %d x %d. Person score %.2f. Keypoints (column0, column1, column2):" % (w, h, scores[best]))
        for i, (a, b, c) in enumerate(person):
            print("  %2d: %7.1f %7.1f %5.2f" % (i, a, b, c))
            if c >= SCORE_MIN:
                cv2.circle(picture, (int(a), int(b)), 4, (0, 255, 255), -1)
                cv2.putText(picture, str(i), (int(a) + 5, int(b) - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)

        face = person[FACE_POINTS]
        seen = face[face[:, 2] >= SCORE_MIN]
        if len(seen) > 0:
            fx, fy = float(np.mean(seen[:, 0])), float(np.mean(seen[:, 1]))
            cv2.circle(picture, (int(fx), int(fy)), 18, (0, 0, 255), 3)
            print("Face x %.2f y %.2f  (0.5/0.5 = centre)" % (fx / INPUT_W, fy / INPUT_H))
        else:
            print("Face points not sure enough (all below %.1f)" % SCORE_MIN)

        cv2.line(picture, (w // 2, 0), (w // 2, h), (255, 255, 255), 1)     # centre cross
        cv2.line(picture, (0, h // 2), (w, h // 2), (255, 255, 255), 1)
        filename = os.path.join(folder, "pose_%s_%d.jpg" % (stamp, number))
        cv2.imwrite(filename, picture)
        print("Saved file:", filename)

    picam2.stop()
except KeyboardInterrupt:
    print("\nStopped.")
except Exception as e:
    print("\nError:", e)
