# Touchless Screen Gesture Control

> **An early-college computer vision playground for controlling a computer screen using bare hand gestures—built with OpenCV, MediaPipe, and Python.**

---

## Why This Project Exists

When I started college, a new wave of **VR headsets, AR smart glasses, and spatial computing devices** was taking off. One thing stood out across almost all of them: **hand gestures** were becoming a natural, everyday way to point, click, pinch, scroll, and navigate interfaces without touching a mouse or keyboard.

Seeing that shift made me ask a simple question: *Could I control my own laptop screen in mid-air using just a regular webcam?*

This repository is the result of that curiosity—a collection of standalone Python prototypes experimenting with turning raw webcam hand landmarks into real OS-level screen interactions.

---

## Why It Matters (Even If It's Rough)

Let's be completely honest: **as production software, this project is pretty rough (borderline nonsense on its own).**  
It's a bunch of separate scripts, hardcoded pixel thresholds, zero unified UI, no test suite, and a few unfinished experiments and quirks.

**But the idea behind it—and continuing to build it—is what makes it worth keeping:**
- **Learning the fundamentals of HCI & Computer Vision:** Mapping noisy 2D webcam landmarks into smooth, usable screen coordinates forces you to wrestle with jitter, coordinate interpolation, smoothing filters, pinch thresholds, and cooldown timers firsthand.
- **Exploring touchless / spatial interaction:** Before you ever build for AR glasses, VR headsets, or assistive touchless interfaces, prototyping cursor movement, drag-and-drop, scrolling, and zoom with MediaPipe teaches you why gesture UX is hard—and how to make it feel natural.
- **A starting point to keep building on:** Every real system starts as messy proof-of-concept scripts. Keeping this repo around (and iterating on it) turns early college curiosity into a foundation for a proper, unified gesture-control suite.

---

## Project Files

Each gesture was prototyped as its own standalone script built on top of the shared hand-tracking module (`objectdetection.py`).

| File | Role | How It Works | Status / Notes |
| :--- | :--- | :--- | :--- |
| `objectdetection.py` | **Core Hand Tracker** | Wraps `mediapipe.solutions.hands` inside the `handDetector` class (`findHands`, `findposition`, `fingersUp`). Imported as `OD` by all gesture scripts. | Core dependency (filename is historical; it tracks hands, not generic objects). |
| `clickgesture.py` | **Air Mouse & Left Click** | `AirMouse` maps index fingertip (`#8`) position inside a frame box to screen coordinates with smoothing (`pynput`), and clicks when index (`#8`) + middle (`#12`) tips come within `20px`. | Working prototype. Press `Esc` to quit. |
| `dragndropgesture.py` | **Pinch Drag & Drop** | Mirrors the camera feed and checks pairwise distances between thumb (`#4`), index (`#8`), and middle (`#12`) tips (`< 45px`). Toggles `autopy.mouse` down/up while moving smoothly. | Working prototype. Displays `DRAGGING` overlay. |
| `finguregesture.py` | **Page-Step Scroll** | Tracks vertical displacement of the index fingertip (`#8`). Moves exceeding `50px` trigger `Page Down` / `Page Up` via `pyautogui` with a `0.3s` cooldown. | Working prototype. Press `q` to quit. |
| `smoothcontrol.py` | **Smooth Scroll** | Uses `ScrollController` with exponential smoothing (`smoothing_factor=0.7`, `sensitivity=6.0`) on index-finger (`#8`) movement for continuous `pyautogui.scroll`. | Working prototype. Press `q` to quit. |
| `zoomControl.py` | **Pinch Zoom** | Compares distances between thumb (`#4`), index (`#8`), and middle (`#12`) tips to fire `Ctrl` + `+` (zoom in) or `Ctrl` + `-` (zoom out), pausing when index and middle fingers touch. | Working prototype. |
| `backgesture.py` | **Back / Fist Gesture** | `backscreen` checks if index, middle, ring, and pinky fingers are folded into a closed fist and logs `"fest"` to the console. | **WIP / Stub** — pose detection only; OS navigation shortcut not wired yet. Press `Esc` to quit. |

---

## Tech Stack & Dependencies

- **Python** (recommended **3.8–3.10** if installing `autopy` from prebuilt wheels)
- **OpenCV** (`opencv-python`) — webcam capture and visual overlays
- **MediaPipe** (`mediapipe`) — 21-point 3D/2D hand landmark tracking
- **NumPy** (`numpy`) — coordinate interpolation (`np.interp`)
- **PyAutoGUI** (`pyautogui`) — keyboard hotkeys and scrolling
- **Pynput** (`pynput`) — mouse movement and clicks (`clickgesture.py`)
- **AutoPy** (`autopy`) — screen sizing, cursor movement, and drag toggle (`clickgesture.py`, `dragndropgesture.py`)

Install the core packages:

```bash
pip install opencv-python mediapipe numpy pyautogui pynput autopy
```

> **Note on `autopy`:** `autopy` can fail to build on newer Python versions (3.11+) without a Rust toolchain or older Python environment. Replacing `autopy` calls with `pyautogui` / `pynput` is a great first cleanup step if you're running on a modern Python version.

---

## Running a Gesture Script

Make sure a webcam is connected, then run any individual prototype from the project root:

```bash
# Air mouse + click
python clickgesture.py

# Pinch drag-and-drop
python dragndropgesture.py

# Smooth continuous scroll
python smoothcontrol.py

# Step-based PageUp / PageDown scroll
python finguregesture.py

# Pinch zoom in / zoom out
python zoomControl.py
```

---

## Known Rough Edges & Future Improvements

Since these were built as quick individual experiments, a few things are intentionally left to improve next:

1. **Unify into one controller:** Combine cursor tracking, clicking, dragging, scrolling, zooming, and navigation into a single multi-mode state machine instead of separate scripts.
2. **Finish `backgesture.py`:** Connect the closed-fist detection (or a swipe gesture) to an actual OS/browser back shortcut (e.g., `Alt + Left`).
3. **Fix minor prototype bugs:**
   - `objectdetection.py`: `fingersUp()` appends `2` instead of `0` for lowered non-thumb fingers, and its standalone `main()` calls `findposition(img)` instead of `detector.findposition(img)`.
   - `smoothcontrol.py`: `FPSCounter.update()` resets `prev_time = 0` locally inside the method instead of using `self.prev_time`.
   - `dragndropgesture.py` & `zoomControl.py`: Add clean `'q'` / `Esc` exit handling and `cap.release()` cleanup.
4. **Modernize mouse automation:** Consolidate `autopy`, `pynput`, and `pyautogui` into one reliable cross-platform library (`pynput` or `pyautogui`) so newer Python versions work out of the box.
5. **Better gesture ergonomics:** Add adaptive distance normalization (relative to hand size instead of fixed pixel thresholds) so gestures work consistently regardless of how close your hand is to the camera.
