#!/usr/bin/env python3
# Shared helper: drives the two pan/tilt servos through the PCA9685 board over I2C.
# Used by servo_test.py and face_track.py, so the servo settings live in ONE place (this file).
#
# How it works:
#   The Pi sends "make channel N's pulse X microseconds wide" to the PCA9685 over two wires (SDA/SCL).
#   The PCA9685 then repeats that pulse 50 times a second by itself, rock steady, until told otherwise.
#   Smooth motion: move_toward() never moves a servo more than MAX_STEP degrees per call.
#
# Run it on its own (python3 servos.py) to centre both servos.

import time
import smbus

# ---- Settings ----
I2C_BUS = 1               # the Pi's main I2C bus (pins 3 = SDA, 5 = SCL)
ADDRESS = 0x40            # PCA9685's default address (i2cdetect shows "40")
PAN_CHANNEL = 0           # servo plugged into header 0 = pan (left/right)
TILT_CHANNEL = 1          # servo plugged into header 1 = tilt (up/down)

PULSE_MIN_US = 500        # pulse width at 0 degrees (MG90S: about 500-2400 us)
PULSE_MAX_US = 2400       # pulse width at 180 degrees
PAN_MIN, PAN_MAX = 10.0, 170.0      # safe angle limits, keep away from the end stops
TILT_MIN, TILT_MAX = 30.0, 150.0
CENTER = 90.0

MAX_STEP = 6.0            # most degrees a servo moves per move_toward() call (6 at 30 calls/s = 180 deg/s)
# ------------------

FREQUENCY = 50            # servo pulses per second
_bus = None


def setup():
    """Wake the PCA9685 up and set it to 50 Hz. Call once at the start."""
    global _bus
    _bus = smbus.SMBus(I2C_BUS)
    prescale = round(25_000_000 / (4096 * FREQUENCY)) - 1      # 121 for 50 Hz (25 MHz internal clock)
    _bus.write_byte_data(ADDRESS, 0x00, 0x10)                  # MODE1: sleep (needed to change the speed)
    _bus.write_byte_data(ADDRESS, 0xFE, prescale)              # PRESCALE: sets 50 Hz
    _bus.write_byte_data(ADDRESS, 0x00, 0x20)                  # MODE1: wake up, auto-increment on
    time.sleep(0.005)
    _bus.write_byte_data(ADDRESS, 0x00, 0xA0)                  # MODE1: restart the outputs


def set_angle(channel, angle):
    """Send one servo straight to an angle (0-180 degrees)."""
    pulse_us = PULSE_MIN_US + (PULSE_MAX_US - PULSE_MIN_US) * angle / 180.0
    ticks = int(pulse_us * 4096 / (1_000_000 / FREQUENCY))     # the PCA9685 counts 4096 ticks per 20 ms
    register = 0x06 + 4 * channel                              # each channel has 4 registers
    _bus.write_i2c_block_data(ADDRESS, register, [0, 0, ticks & 0xFF, ticks >> 8])


def limit(pan, tilt):
    """Keep angles inside the safe limits."""
    return min(max(pan, PAN_MIN), PAN_MAX), min(max(tilt, TILT_MIN), TILT_MAX)


def step_toward(now, target):
    """Move 'now' toward 'target', but never more than MAX_STEP in one go."""
    change = max(-MAX_STEP, min(MAX_STEP, target - now))
    return now + change


def move_toward(now_pan, now_tilt, target_pan, target_tilt):
    """One smooth step toward the target. Returns the new (pan, tilt)."""
    target_pan, target_tilt = limit(target_pan, target_tilt)
    pan = step_toward(now_pan, target_pan)
    tilt = step_toward(now_tilt, target_tilt)
    set_angle(PAN_CHANNEL, pan)
    set_angle(TILT_CHANNEL, tilt)
    return pan, tilt


def relax():
    """Stop sending pulses: the servos go limp (no holding force, no buzzing)."""
    for channel in (PAN_CHANNEL, TILT_CHANNEL):
        _bus.write_i2c_block_data(ADDRESS, 0x06 + 4 * channel, [0, 0, 0, 0x10])   # "always off"


if __name__ == "__main__":
    setup()
    set_angle(PAN_CHANNEL, CENTER)
    set_angle(TILT_CHANNEL, CENTER)
    print("Both servos at %.0f degrees (centre)." % CENTER)
