#!/usr/bin/env python3
# Step 1 (camera check): take one photo with the AI Camera and save it.
# Run on the Pi 5. Saves to Output/snapshots/ next to this script.

import os
import time
from datetime import datetime
from picamera2 import Picamera2

# ---- Settings ----
OUTPUT_FOLDER = "Output/snapshots"
# ------------------

here = os.path.dirname(os.path.abspath(__file__))
folder = os.path.join(here, OUTPUT_FOLDER)
os.makedirs(folder, exist_ok=True)
filename = os.path.join(folder, datetime.now().strftime("snapshot_%Y%m%d_%H%M%S.jpg"))

try:
    picam2 = Picamera2()
    picam2.configure(picam2.create_still_configuration())
    picam2.start()
    time.sleep(2)                 # let the brightness settle
    picam2.capture_file(filename)
    picam2.stop()
    print("Saved file:", filename)
except Exception as e:
    print("Camera error:", e)
    print("Check the ribbon cable, then run: rpicam-hello --list-cameras")
