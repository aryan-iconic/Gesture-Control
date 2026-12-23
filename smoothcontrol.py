
import cv2
import numpy as np
import time
import pyautogui
import objectdetection as OD


class ScrollController:
    
    def __init__(self, smoothing_factor=0.7, sensitivity=6.0):
        self.smoothing_factor = smoothing_factor
        self.sensitivity = sensitivity
        self.prev_y = None
        self.smoothed_y = 0
    
    def update(self, current_y):
        if self.prev_y is None:
            self.prev_y = current_y
            return
        
        diff = current_y - self.prev_y
        self.smoothed_y = (self.smoothing_factor * self.smoothed_y + 
                          (1 - self.smoothing_factor) * diff)
        
        scroll_amount = int(-self.smoothed_y * self.sensitivity)
        
        if abs(scroll_amount) > 0:
            pyautogui.scroll(scroll_amount)
        
        self.prev_y = current_y
    
    def reset(self):
        self.prev_y = None
        self.smoothed_y = 0


class FPSCounter:
    
    def __init__(self):
        self.prev_time = 0
        self.current_fps = 0
    
    def update(self):
        prev_time = 0
        current_time = time.time()
        self.current_fps = 1 / (current_time - prev_time)
        self.prev_time = current_time
        return int(self.current_fps)


def draw_ui_elements(img, fps, finger_pos=None):
    cv2.putText(img, f'FPS: {fps}', (40, 50), 
                cv2.FONT_HERSHEY_COMPLEX, 1, (255, 0, 0), 3)
    
    if finger_pos is not None:
        x, y = finger_pos
        cv2.circle(img, (x, y), 12, (255, 0, 0), cv2.FILLED)
        cv2.circle(img, (x, y), 15, (0, 255, 0), 2) 


def main():
    CAMERA_WIDTH = 1280
    CAMERA_HEIGHT = 960
    DETECTION_CONFIDENCE = 0.8
    
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
    
    detector = OD.handDetector(detectionCon=DETECTION_CONFIDENCE)
    scroll_controller = ScrollController()
    fps_counter = FPSCounter()
    
    print("Hand Gesture Scroll Controller")
    print("Move your index finger up/down to scroll")
    print("Press 'q' to quit")
    
    try:
        while True:
            success, img = cap.read()
            if not success:
                print("Failed to read from camera")
                break
            
            img = detector.findHands(img)
            landmark_list = detector.findposition(img, draw=False)
            
            finger_pos = None
            if len(landmark_list) != 0:
                x, y = landmark_list[8][1], landmark_list[8][2]
                finger_pos = (x, y)
                
                scroll_controller.update(y)
            else:
                scroll_controller.reset()
            
            fps = fps_counter.update()
            
            draw_ui_elements(img, fps, finger_pos)
            
            cv2.imshow("Hand Gesture Scroll Controller", img)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("Application closed")


if __name__ == "__main__":
    main()