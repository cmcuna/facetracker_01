// Pico 2 servo driver for the face tracker.
//
// The Raspberry Pi 5 sends target angles over USB as a line of text:
//     "<pan> <tilt>\n"      e.g. "92.5 80.0\n"
// The Pico moves each servo toward its target a little at a time (MAX_STEP every UPDATE_MS),
// so motion stays smooth even if the Pi sends jumpy or late commands.
// Send "?" to get the current and target angles back (handy in the Serial Monitor).

#include <Arduino.h>
#include <Servo.h>

// ---- Settings ----
const int PIN_PAN  = 20;          // GP20 = physical pin 26 (left/right servo signal wire)
const int PIN_TILT = 21;          // GP21 = physical pin 27 (up/down servo signal wire)

const float PAN_MIN  = 10,  PAN_MAX  = 170;   // safe angle limits (degrees), keep away from the end stops
const float TILT_MIN = 30,  TILT_MAX = 150;
const float START_ANGLE = 90;                 // both servos centre at power-up

const int   PULSE_MIN_US = 500;   // pulse width at 0 degrees (SG90/MG90S: about 500-2400 us)
const int   PULSE_MAX_US = 2400;  // pulse width at 180 degrees

const int   UPDATE_MS = 10;       // move the servos every 10 ms (100 times a second)
const float MAX_STEP  = 2.0;      // at most 2 degrees per update = 200 degrees per second
// ------------------

Servo panServo, tiltServo;
float panNow = START_ANGLE, tiltNow = START_ANGLE;        // where the servos are now
float panTarget = START_ANGLE, tiltTarget = START_ANGLE;  // where the Pi wants them
String line = "";                                         // text received so far

int angleToMicroseconds(float angle) {
  return PULSE_MIN_US + (int)((PULSE_MAX_US - PULSE_MIN_US) * angle / 180.0);
}

// Move "now" toward "target", but never more than MAX_STEP in one go.
float stepToward(float now, float target) {
  float change = target - now;
  if (change > MAX_STEP)  change = MAX_STEP;
  if (change < -MAX_STEP) change = -MAX_STEP;
  return now + change;
}

void handleLine(String text) {
  text.trim();
  if (text == "?") {
    Serial.printf("pan %.1f tilt %.1f  (target %.1f %.1f)\n", panNow, tiltNow, panTarget, tiltTarget);
    return;
  }
  int space = text.indexOf(' ');
  if (space < 0) return;                       // not "<pan> <tilt>": ignore it
  float pan  = text.substring(0, space).toFloat();
  float tilt = text.substring(space + 1).toFloat();
  panTarget  = constrain(pan,  PAN_MIN,  PAN_MAX);
  tiltTarget = constrain(tilt, TILT_MIN, TILT_MAX);
}

void setup() {
  Serial.begin(115200);
  panServo.attach(PIN_PAN, PULSE_MIN_US, PULSE_MAX_US);
  tiltServo.attach(PIN_TILT, PULSE_MIN_US, PULSE_MAX_US);
  panServo.writeMicroseconds(angleToMicroseconds(panNow));
  tiltServo.writeMicroseconds(angleToMicroseconds(tiltNow));
}

void loop() {
  // 1. Read any text from the Pi, one line at a time.
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      handleLine(line);
      line = "";
    } else if (line.length() < 40) {
      line += c;
    }
  }

  // 2. Every UPDATE_MS, nudge both servos toward their targets.
  static unsigned long lastUpdate = 0;
  if (millis() - lastUpdate >= UPDATE_MS) {
    lastUpdate = millis();
    panNow  = stepToward(panNow,  panTarget);
    tiltNow = stepToward(tiltNow, tiltTarget);
    panServo.writeMicroseconds(angleToMicroseconds(panNow));
    tiltServo.writeMicroseconds(angleToMicroseconds(tiltNow));
  }
}
