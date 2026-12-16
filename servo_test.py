#!/usr/bin/env python3
# Step 2 (servo check): centre both servos, then sweep pan and tilt smoothly, through the PCA9685.
# Run on the Pi 5 with the PCA9685 wired to the Pi's I2C pins and the 5 V adapter on its V+ terminal.
# Servo settings (channels, limits, speed) are in servos.py. Saves nothing.

import time
import servos

# ---- Settings ----
SWEEP = 30            # degrees each side of centre
STEP_TIME = 0.033     # seconds between smooth steps (about 30 per second, like the camera)
# ------------------


def glide(pan, tilt, target_pan, target_tilt):
    """Move smoothly to the target, printing where we are."""
    while (round(pan, 1), round(tilt, 1)) != servos.limit(target_pan, target_tilt):
        pan, tilt = servos.move_toward(pan, tilt, target_pan, target_tilt)
        time.sleep(STEP_TIME)
    print("pan %5.1f  tilt %5.1f" % (pan, tilt))
    time.sleep(1.0)
    return pan, tilt


try:
    servos.setup()
    pan = tilt = servos.CENTER
    servos.set_angle(servos.PAN_CHANNEL, pan)
    servos.set_angle(servos.TILT_CHANNEL, tilt)
    print("Centre: pan %.1f tilt %.1f" % (pan, tilt))
    time.sleep(1.5)

    print("Pan left and right:")
    for target in (servos.CENTER - SWEEP, servos.CENTER + SWEEP, servos.CENTER):
        pan, tilt = glide(pan, tilt, target, servos.CENTER)

    print("Tilt up and down:")
    for target in (servos.CENTER - SWEEP, servos.CENTER + SWEEP, servos.CENTER):
        pan, tilt = glide(pan, tilt, servos.CENTER, target)

    print("Done. Servos left at centre.")
except OSError as e:
    print("I2C error:", e)
    print("Check: I2C enabled (sudo raspi-config), wiring SDA/SCL/3.3V/GND, and 'i2cdetect -y 1' shows 40.")
except KeyboardInterrupt:
    print("\nStopped.")
