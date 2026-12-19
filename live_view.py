# Debug helper: shows what the camera sees in a web browser on the Mac, while face_track.py runs.
# Open  http://facetracker.local:8000  in Safari/Chrome.
#
# Only used when SHOW_VIEW = True in face_track.py. Not needed for tracking: to remove it later, delete this file
# and the lines marked "live view" in face_track.py.
#
# How it works: face_track.py hands each camera picture to show(). This file draws the face circle, centre cross
# and numbers on it, turns it into a JPEG, and a tiny web server (Python standard library) keeps sending the
# newest JPEG to the browser ("MJPEG stream": the browser shows it as a moving picture).

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import cv2

_latest_jpeg = None                  # newest picture, as JPEG bytes
_new_picture = threading.Condition() # lets the web server wait for the next picture

PAGE = b"""<html><head><title>Facetracker live view</title></head>
<body style="margin:0;background:#000;text-align:center">
<img src="/stream" style="height:100vh;max-width:100%;object-fit:contain">
</body></html>"""


def show(picture, face, pan, tilt):
    """Draw on one camera picture (as given by request.make_array("main")) and publish it."""
    global _latest_jpeg
    image = cv2.cvtColor(picture, cv2.COLOR_RGBA2BGR)
    h, w = image.shape[:2]
    cv2.line(image, (w // 2, 0), (w // 2, h), (255, 255, 255), 1)          # centre cross
    cv2.line(image, (0, h // 2), (w, h // 2), (255, 255, 255), 1)
    if face is None:
        text = "no face   pan %.1f  tilt %.1f" % (pan, tilt)
    else:
        x, y, score = face
        cv2.circle(image, (int(x * w), int(y * h)), 20, (0, 0, 255), 3)     # red circle = face position
        text = "face x %.2f y %.2f   pan %.1f  tilt %.1f" % (x, y, pan, tilt)
    cv2.putText(image, text, (10, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
    cv2.putText(image, text, (10, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

    ok, jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 70])
    if ok:
        with _new_picture:
            _latest_jpeg = jpeg.tobytes()
            _new_picture.notify_all()


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(PAGE)
        elif self.path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.end_headers()
            try:
                while True:
                    with _new_picture:
                        _new_picture.wait(timeout=2)
                        jpeg = _latest_jpeg
                    if jpeg is None:
                        continue
                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(jpeg))
                    self.wfile.write(jpeg)
                    self.wfile.write(b"\r\n")
            except (BrokenPipeError, ConnectionResetError):
                pass                                  # browser tab closed: fine
        else:
            self.send_error(404)

    def log_message(self, *args):
        pass                                          # keep the terminal quiet


def start(port=8000):
    """Start the web server in the background (it stops when face_track.py stops)."""
    server = ThreadingHTTPServer(("", port), _Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print("Live view: open http://facetracker.local:%d on the Mac" % port)
