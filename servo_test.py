#!/usr/bin/env python3
# Step 2 (servo check): centre both servos, then sweep pan and tilt, through the Pico.
# Run on the Pi 5 with the Pico (running pico_servo) plugged into a Pi USB port.
# Saves nothing.

import glob
import time
import serial

# ---- Settings ----
PORT = ""             # "" = find the Pico automatically (/dev/ttyACM*)
CENTER_PAN = 90
CENTER_TILT = 90
SWEEP = 30            # degrees each side of centre
# ------------------


def open_pico():
    port = PORT or (sorted(glob.glob("/dev/ttyACM*")) or [None])[0]
    if port is None:
        raise RuntimeError("No Pico found (no /dev/ttyACM*). Is it plugged in and running pico_servo?")
    print("Pico on", port)
    ser = serial.Serial(port, 115200, timeout=1)
    time.sleep(2)     # the Pico may restart when the port opens
    return ser


def move(ser, pan, tilt, wait):
    ser.write(("%.1f %.1f\n" % (pan, tilt)).encode())
    print("pan %5.1f  tilt %5.1f" % (pan, tilt))
    time.sleep(wait)


try:
    ser = open_pico()
    move(ser, CENTER_PAN, CENTER_TILT, 1.5)
    for pan in (CENTER_PAN - SWEEP, CENTER_PAN + SWEEP, CENTER_PAN):
        move(ser, pan, CENTER_TILT, 1.5)
    for tilt in (CENTER_TILT - SWEEP, CENTER_TILT + SWEEP, CENTER_TILT):
        move(ser, CENTER_PAN, tilt, 1.5)
    ser.write(b"?\n")
    print("Pico says:", ser.readline().decode(errors="replace").strip())
    ser.close()
except Exception as e:
    print("Error:", e)
