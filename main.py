"""
Unified Gesture Screen Controller (main.py)

Combines all gesture prototypes in this folder into a single webcam loop
so they can run together without fighting over the camera handle or cursor.

Uses the shared MediaPipe wrapper in objectdetection.py and drives the OS
with pynput + pyautogui (no autopy/Rust dependency required).

Hotkeys (in the preview window):
    0 / a   : ALL mode (cursor, click, drag, zoom, back-fist with priority)
    1       : CURSOR mode (air mouse, left click, 3-finger drag & drop)
    2       : SMOOTH SCROLL mode (continuous index-finger scrolling)
    3       : PAGE SCROLL mode (step PageUp / PageDown flicks)
    4       : ZOOM mode (pinch Ctrl+Plus / Ctrl+Minus)
    5       : BACK mode (closed-fist Alt+Left navigation)
    Space   : Pause / Resume OS actions
    q / Esc : Quit safely
"""

import math
import time

import cv2
import numpy as np
import pyautogui
from pynput.mouse import Button, Controller as MouseController

import objectdetection as OD

pyautogui.FAILSAFE = False

CAM_WIDTH, CAM_HEIGHT = 640, 480
FRAME_REDUCTION = 100
DETECTION_CONFIDENCE = 0.7

# Landmark IDs (MediaPipe Hands)
THUMB_TIP = 4
INDEX_TIP = 8
MIDDLE_TIP = 12

# Gesture thresholds (pixels)
CLICK_DIST = 20
DRAG_PINCH_DIST = 45
ZOOM_IN_DIST = 22
ZOOM_OUT_DIST = 20
ZOOM_PAUSE_DIST = 18
PAGE_SCROLL_THRESHOLD = 50


class UnifiedGestureController:
    def __init__(self, cam_width=CAM_WIDTH, cam_height=CAM_HEIGHT, frame_r=FRAME_REDUCTION):
        self.wcam = cam_width
        self.hcam = cam_height
        self.frame_r = frame_r

        self.wscr, self.hscr = pyautogui.size()
        self.mouse = MouseController()

        # Modes: ALL, CURSOR, SMOOTH_SCROLL, PAGE_SCROLL, ZOOM, BACK
        self.mode = "ALL"
        self.paused = False
        self.status_text = "Ready"

        # Cursor smoothing state
        self.cursor_smoothening = 7
        self.drag_smoothening = 15
        self.ploc_x, self.ploc_y = self.wscr / 2, self.hscr / 2

        # Click / drag state
        self.last_click_time = 0.0
        self.click_cooldown = 0.35
        self.dragging = False
        self.pinch_release_frames = 0
        self.pinch_release_threshold = 2

        # Smooth scroll state (from smoothcontrol.py)
        self.scroll_smoothing = 0.7
        self.scroll_sensitivity = 6.0
        self.smooth_prev_y = None
        self.smoothed_dy = 0.0

        # Page scroll state (from finguregesture.py)
        self.page_prev_y = None
        self.page_cooldown = 0.3
        self.last_page_time = 0.0

        # Zoom state (from zoomControl.py)
        self.zoom_cooldown = 0.45
        self.last_zoom_time = 0.0

        # Back / fist state (from backgesture.py)
        self.back_cooldown = 1.0
        self.last_back_time = 0.0

        # FPS tracking
        self.prev_frame_time = time.time()
        self.fps = 0

    def set_mode(self, mode):
        if self.dragging:
            self._release_drag()
        self.mode = mode
        self.smooth_prev_y = None
        self.smoothed_dy = 0.0
        self.page_prev_y = None
        self.status_text = f"Mode: {mode}"

    def _release_drag(self):
        try:
            self.mouse.release(Button.left)
        except Exception:
            pass
        self.dragging = False
        self.pinch_release_frames = 0

    def _move_cursor(self, x, y, smoothening):
        x3 = np.interp(x, (self.frame_r, self.wcam - self.frame_r), (0, self.wscr))
        y3 = np.interp(y, (self.frame_r, self.hcam - self.frame_r), (0, self.hscr))

        cloc_x = self.ploc_x + (x3 - self.ploc_x) / smoothening
        cloc_y = self.ploc_y + (y3 - self.ploc_y) / smoothening

        self.mouse.position = (cloc_x, cloc_y)
        self.ploc_x, self.ploc_y = cloc_x, cloc_y

    @staticmethod
    def _is_closed_fist(lm_list):
        index_folded = lm_list[8][2] > lm_list[6][2]
        middle_folded = lm_list[12][2] > lm_list[10][2]
        ring_folded = lm_list[16][2] > lm_list[14][2]
        pinky_folded = lm_list[20][2] > lm_list[18][2]
        return index_folded and middle_folded and ring_folded and pinky_folded

    def _handle_back(self, lm_list, now):
        if self._is_closed_fist(lm_list):
            if now - self.last_back_time > self.back_cooldown:
                pyautogui.hotkey("alt", "left")
                self.last_back_time = now
                self.status_text = "BACK (Alt+Left)"
                print("Back gesture triggered (Alt+Left)")
            else:
                self.status_text = "FIST (cooldown)"
            return True
        return False

    def _handle_drag(self, img, lm_list):
        x_idx, y_idx = lm_list[INDEX_TIP][1], lm_list[INDEX_TIP][2]
        x_thm, y_thm = lm_list[THUMB_TIP][1], lm_list[THUMB_TIP][2]
        x_mid, y_mid = lm_list[MIDDLE_TIP][1], lm_list[MIDDLE_TIP][2]

        d_idx_thm = math.hypot(x_idx - x_thm, y_idx - y_thm)
        d_thm_mid = math.hypot(x_thm - x_mid, y_thm - y_mid)
        d_idx_mid = math.hypot(x_idx - x_mid, y_idx - y_mid)

        is_pinching = (
            d_idx_thm < DRAG_PINCH_DIST
            and d_thm_mid < DRAG_PINCH_DIST
            and d_idx_mid < DRAG_PINCH_DIST
        )

        if is_pinching:
            self.pinch_release_frames = 0
            if not self.dragging:
                try:
                    self.mouse.press(Button.left)
                    self.dragging = True
                    print("Mouse Down (Drag Started)")
                except Exception:
                    pass
            self._move_cursor(x_idx, y_idx, self.drag_smoothening)
            cv2.circle(img, (x_idx, y_idx), 14, (0, 255, 0), cv2.FILLED)
            self.status_text = "DRAGGING"
            return True

        if self.dragging:
            self.pinch_release_frames += 1
            if self.pinch_release_frames > self.pinch_release_threshold:
                self._release_drag()
                print("Mouse Up (Drag Released)")
                self.status_text = "DROP"
        return False

    def _handle_cursor_and_click(self, img, lm_list, fingers, now):
        x_idx, y_idx = lm_list[INDEX_TIP][1], lm_list[INDEX_TIP][2]
        x_mid, y_mid = lm_list[MIDDLE_TIP][1], lm_list[MIDDLE_TIP][2]

        # Note: objectdetection.fingersUp() returns 1 for up and 2 (or 0) for down.
        if fingers[1] == 1:
            self._move_cursor(x_idx, y_idx, self.cursor_smoothening)
            cv2.circle(img, (x_idx, y_idx), 8, (255, 0, 255), cv2.FILLED)
            self.status_text = "CURSOR"

            if fingers[2] == 1:
                dist = math.hypot(x_idx - x_mid, y_idx - y_mid)
                if dist < CLICK_DIST and (now - self.last_click_time) > self.click_cooldown:
                    self.mouse.click(Button.left, 1)
                    self.last_click_time = now
                    cv2.circle(img, (x_idx, y_idx), 14, (0, 255, 255), cv2.FILLED)
                    self.status_text = "LEFT CLICK"
                    print("Left click triggered")
            return True
        return False

    def _handle_zoom(self, img, lm_list, now):
        x_idx, y_idx = lm_list[INDEX_TIP][1], lm_list[INDEX_TIP][2]
        x_thm, y_thm = lm_list[THUMB_TIP][1], lm_list[THUMB_TIP][2]
        x_mid, y_mid = lm_list[MIDDLE_TIP][1], lm_list[MIDDLE_TIP][2]

        zoom_in = math.hypot(x_idx - x_thm, y_idx - y_thm)
        zoom_out = math.hypot(x_mid - x_thm, y_mid - y_thm)
        no_zoom = math.hypot(x_idx - x_mid, y_idx - y_mid)

        if no_zoom < ZOOM_PAUSE_DIST:
            return False

        if zoom_in < ZOOM_IN_DIST and (now - self.last_zoom_time) > self.zoom_cooldown:
            pyautogui.hotkey("ctrl", "+")
            self.last_zoom_time = now
            cv2.circle(img, (x_thm, y_thm), 12, (0, 200, 255), cv2.FILLED)
            self.status_text = "ZOOM IN"
            print("Zoom in")
            return True

        if zoom_out < ZOOM_OUT_DIST and (now - self.last_zoom_time) > self.zoom_cooldown:
            pyautogui.hotkey("ctrl", "-")
            self.last_zoom_time = now
            cv2.circle(img, (x_mid, y_mid), 12, (255, 160, 0), cv2.FILLED)
            self.status_text = "ZOOM OUT"
            print("Zoom out")
            return True

        return False

    def _handle_smooth_scroll(self, img, lm_list):
        x, y = lm_list[INDEX_TIP][1], lm_list[INDEX_TIP][2]
        cv2.circle(img, (x, y), 10, (255, 0, 0), cv2.FILLED)

        if self.smooth_prev_y is None:
            self.smooth_prev_y = y
            self.status_text = "SMOOTH SCROLL"
            return

        diff = y - self.smooth_prev_y
        self.smoothed_dy = (
            self.scroll_smoothing * self.smoothed_dy
            + (1 - self.scroll_smoothing) * diff
        )
        scroll_amount = int(-self.smoothed_dy * self.scroll_sensitivity)
        if abs(scroll_amount) > 0:
            pyautogui.scroll(scroll_amount)
            direction = "UP" if scroll_amount > 0 else "DOWN"
            self.status_text = f"SCROLL {direction} ({scroll_amount})"
        self.smooth_prev_y = y

    def _handle_page_scroll(self, img, lm_list, now):
        x, y = lm_list[INDEX_TIP][1], lm_list[INDEX_TIP][2]
        cv2.circle(img, (x, y), 10, (0, 180, 255), cv2.FILLED)

        if self.page_prev_y is not None and (now - self.last_page_time) > self.page_cooldown:
            diff = y - self.page_prev_y
            if diff > PAGE_SCROLL_THRESHOLD:
                pyautogui.press("pagedown")
                self.last_page_time = now
                self.status_text = "PAGE DOWN"
                print("Scroll down (PageDown)")
            elif diff < -PAGE_SCROLL_THRESHOLD:
                pyautogui.press("pageup")
                self.last_page_time = now
                self.status_text = "PAGE UP"
                print("Scroll up (PageUp)")

        self.page_prev_y = y

    def process(self, img, lm_list, fingers):
        now = time.time()

        if self.paused:
            if self.dragging:
                self._release_drag()
            self.status_text = "PAUSED (Press Space)"
            return

        if len(lm_list) < 21:
            self.smooth_prev_y = None
            self.smoothed_dy = 0.0
            self.page_prev_y = None
            if self.dragging:
                self._release_drag()
            self.status_text = "No hand detected"
            return

        # Draw key fingertip markers
        for tip_id in (THUMB_TIP, INDEX_TIP, MIDDLE_TIP):
            cx, cy = lm_list[tip_id][1], lm_list[tip_id][2]
            cv2.circle(img, (cx, cy), 5, (255, 0, 255), cv2.FILLED)

        if self.mode == "ALL":
            # Priority order prevents conflicting actions on the same frame
            if self._handle_drag(img, lm_list):
                return
            if self._handle_back(lm_list, now):
                return
            if self._handle_zoom(img, lm_list, now):
                return
            self._handle_cursor_and_click(img, lm_list, fingers, now)
        elif self.mode == "CURSOR":
            if self._handle_drag(img, lm_list):
                return
            self._handle_cursor_and_click(img, lm_list, fingers, now)
        elif self.mode == "SMOOTH_SCROLL":
            self._handle_smooth_scroll(img, lm_list)
        elif self.mode == "PAGE_SCROLL":
            self._handle_page_scroll(img, lm_list, now)
        elif self.mode == "ZOOM":
            if not self._handle_zoom(img, lm_list, now):
                self.status_text = "ZOOM (Pinch thumb+index / thumb+middle)"
        elif self.mode == "BACK":
            if not self._handle_back(lm_list, now):
                self.status_text = "BACK (Make a fist)"

    def update_fps(self):
        now = time.time()
        dt = now - self.prev_frame_time
        self.fps = int(1 / dt) if dt > 0 else 0
        self.prev_frame_time = now

    def draw_hud(self, img):
        if self.mode in ("ALL", "CURSOR"):
            cv2.rectangle(
                img,
                (self.frame_r, self.frame_r),
                (self.wcam - self.frame_r, self.hcam - self.frame_r),
                (255, 0, 255),
                2,
            )

        # Top HUD banner
        cv2.rectangle(img, (0, 0), (self.wcam, 62), (20, 20, 20), cv2.FILLED)
        mode_color = (0, 165, 255) if self.paused else (0, 255, 140)
        cv2.putText(
            img,
            f"MODE: {self.mode}",
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            mode_color,
            2,
        )
        cv2.putText(
            img,
            f"FPS: {self.fps}",
            (self.wcam - 110, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2,
        )
        cv2.putText(
            img,
            self.status_text,
            (10, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (220, 220, 220),
            1,
        )

        # Bottom hotkey hint bar
        cv2.rectangle(img, (0, self.hcam - 28), (self.wcam, self.hcam), (20, 20, 20), cv2.FILLED)
        cv2.putText(
            img,
            "0:All  1:Cursor  2:SmoothScr  3:PageScr  4:Zoom  5:Back  Space:Pause  Q:Quit",
            (8, self.hcam - 9),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            (200, 200, 200),
            1,
        )

    def cleanup(self):
        if self.dragging:
            self._release_drag()


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam (index 0).")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_HEIGHT)

    detector = OD.handDetector(maxHands=1, detectionCon=DETECTION_CONFIDENCE)
    controller = UnifiedGestureController(CAM_WIDTH, CAM_HEIGHT, FRAME_REDUCTION)

    print("Unified Gesture Screen Controller started.")
    print("Keys: 0/a=All, 1=Cursor+Drag, 2=SmoothScroll, 3=PageScroll, 4=Zoom, 5=Back, Space=Pause, q/Esc=Quit")

    try:
        while True:
            success, img = cap.read()
            if not success:
                print("Failed to read frame from webcam.")
                break

            img = cv2.flip(img, 1)
            img = detector.findHands(img)
            lm_list = detector.findposition(img, draw=False)
            fingers = detector.fingersUp() if len(lm_list) >= 21 else [0, 0, 0, 0, 0]

            controller.process(img, lm_list, fingers)
            controller.update_fps()
            controller.draw_hud(img)

            cv2.imshow("Gesture Screen Control (Unified)", img)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            elif key in (ord("0"), ord("a")):
                controller.set_mode("ALL")
            elif key == ord("1"):
                controller.set_mode("CURSOR")
            elif key == ord("2"):
                controller.set_mode("SMOOTH_SCROLL")
            elif key == ord("3"):
                controller.set_mode("PAGE_SCROLL")
            elif key == ord("4"):
                controller.set_mode("ZOOM")
            elif key == ord("5"):
                controller.set_mode("BACK")
            elif key == ord(" "):
                controller.paused = not controller.paused
                print("Paused" if controller.paused else "Resumed")
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    finally:
        controller.cleanup()
        cap.release()
        cv2.destroyAllWindows()
        print("Resources released.")


if __name__ == "__main__":
    main()
