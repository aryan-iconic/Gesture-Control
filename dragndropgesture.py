import cv2
import numpy as np
import objectdetection as OD
import time
import math
import autopy

cap = cv2.VideoCapture(0)
wScr, hScr = autopy.screen.size()

smoothening = 15
frameR = 100 
wcam , hcam = 640, 480
plocX, plocY = 0, 0 
clocX, clocY = 0, 0
dragging = False
prev_pinch = False

cap.set(3, wcam)
cap.set(4, hcam)

pinch_counter = 0
pinch_threshold = 1

detector = OD.handDetector()

while True:
    success , img = cap.read()
    img = cv2.flip(img, 1) 
    img = detector.findHands(img)
    LmList = detector.findposition(img, draw = False)
    cv2.rectangle(img, (frameR, frameR), (wcam - frameR, hcam - frameR), 
                     (255, 0, 255), 2)
    if len(LmList) != 0:
        x1, y1 = LmList[8][1], LmList[8][2]
        x2, y2 = LmList[4][1], LmList[4][2]
        x3, y3 = LmList[12][1], LmList[12][2]

        cv2.circle(img, (x1, y1), 5, (255, 0, 255), cv2.FILLED)
        cv2.circle(img, (x2, y2), 5, (255, 0, 255), cv2.FILLED)
        cv2.circle(img, (x3, y3), 5, (255, 0, 255), cv2.FILLED)
        
        z1 = math.hypot((x1-x2), (y1-y2))
        z2 = math.hypot((x2-x3), (y2-y3)) 
        z3 = math.hypot((x1-x3), (y1-y3))

        is_pinching = z1 < 45 and z2 < 45 and z3 < 45
        

        x3 = np.interp(x1, (frameR, wcam - frameR), (0, wScr))
        y3 = np.interp(y1, (frameR, hcam - frameR), (0, hScr))

        clocX = plocX + (x3 - plocX) / smoothening
        clocY = plocY + (y3 - plocY) / smoothening

        try:
            autopy.mouse.move(clocX, clocY)
        except Exception as e:
            pass
        if is_pinching: 
            pinch_counter = 0
            if not prev_pinch:
                try:
                    print("Mouse Down Triggered")
                    autopy.mouse.toggle(down=True)
                    dragging = True
                    prev_pinch = True
                except Exception as e:
                    pass
                    
        elif not is_pinching and prev_pinch:
            pinch_counter += 1
            if pinch_counter > pinch_threshold:
                try:
                    print("Mouse UP Triggered")
                    autopy.mouse.toggle(down=False)
                    dragging = False
                    prev_pinch = False
                    pinch_counter = 0
                except Exception as e:
                    pass
   
            
        plocX, plocY = clocX, clocY
            
        if is_pinching:
            cv2.circle(img, (x1, y1), 15, (0, 255, 0), cv2.FILLED)
            cv2.putText(img, "DRAGGING", (10, 90), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
            
        cv2.putText(img, f"D1: {int(z1)} D2: {int(z2)} D3: {int(z3)}", 
                    (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    if success:
        cv2.imshow("Image" , img)
        cv2.waitKey(2)