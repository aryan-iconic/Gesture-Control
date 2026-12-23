import cv2
import pyautogui as pg
import time
import objectdetection as OD
import numpy as np 
import math        

pg.FAILSAFE = False


wcam, hcam = 640 , 480
cap = cv2.VideoCapture(0)
cap.set(3, wcam)
cap.set(4, hcam)

detector = OD.handDetector()
threshold1 = 20
threshold2 = 18
separation_bw = 18

while True:
    success, img = cap.read()
    img = detector.findHands(img)
    LmList = detector.findposition(img, draw = False)
    if len(LmList) != 0:
        x1, y1 = LmList[8][1], LmList[8][2]
        x2, y2 = LmList[4][1], LmList[4][2]
        x3, y3 = LmList[12][1], LmList[12][2]

        cv2.circle(img, (x1, y1), 5, (255, 0, 255), cv2.FILLED)
        cv2.circle(img, (x2, y2), 5, (255, 0, 255), cv2.FILLED)
        cv2.circle(img, (x3, y3), 5, (255, 0, 255), cv2.FILLED)

        zoom_in = math.hypot(x1 - x2, y1 -y2)
        zoom_out = math.hypot(x3 - x2, y3 - y2)
        no_zoom = math.hypot(x1-x3, y1-y3) 

        if no_zoom < separation_bw:
            print ("no zoom")
        elif zoom_in < threshold1:
            print("zooming in......")
            pg.hotkey('ctrl', '+')
            time.sleep(0.5)
        elif zoom_out < threshold2:
            print("zooming out......")
            pg.hotkey('ctrl', '-')
            time.sleep(0.5)

    if success:
        cv2.imshow("Image",img)
        cv2.waitKey(1)


