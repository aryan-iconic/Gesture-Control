import cv2
import numpy as np
import time 
import objectdetection as OD
import pyautogui

WCAM, HCAM = 1280, 960
SCROLL_THRESHOLD = 50
DETECTION_CONFIDENCE = 0.8
INDEX_FINGER_TIP = 8

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, WCAM)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HCAM)

ptime = 0

prev_y = 0
cooldown_time = 0
COOLDOWN_DURATION = 0.3 

detector = OD.handDetector(detectionCon=DETECTION_CONFIDENCE)

print("Hand Gesture Scroll Control Started")
print("Move index finger up/down to scroll")
print("Press 'q' to quit")

try:
    while True:
        success, img = cap.read()
        if not success:
            print("Failed to capture frame")
            break
        
        img = detector.findHands(img)
        lm_list = detector.findposition(img, draw=False)
        
        if len(lm_list) != 0:
            x1, y1 = lm_list[INDEX_FINGER_TIP][1], lm_list[INDEX_FINGER_TIP][2]
            
            cv2.circle(img, (x1, y1), 12, (255, 0, 0), cv2.FILLED)
            
            if prev_y != 0 and time.time() - cooldown_time > COOLDOWN_DURATION:
                diff = y1 - prev_y
                
                if diff > SCROLL_THRESHOLD:
                    print("Scroll down")
                    pyautogui.press("pagedown")
                    cooldown_time = time.time()
                elif diff < -SCROLL_THRESHOLD:
                    print("Scroll up")
                    pyautogui.press("pageup")
                    cooldown_time = time.time()
            
            prev_y = y1
        
        ctime = time.time()
        fps = 1 / (ctime - ptime) if ptime != 0 else 0
        ptime = ctime
        
        cv2.putText(img, f'FPS: {int(fps)}', (40, 50), 
                    cv2.FONT_HERSHEY_COMPLEX, 1, (255, 0, 0), 3)
        
        cv2.imshow("Hand Gesture Scroll Control", img)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("Exiting...")
            break

except KeyboardInterrupt:
    print("\nInterrupted by user")

finally:
    cap.release()
    cv2.destroyAllWindows()
    print("Resources released")