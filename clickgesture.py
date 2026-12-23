import cv2
import time 
import pyautogui as pg
import numpy as np
from pynput.mouse import Controller, Button
import objectdetection as OD
import math
import autopy

class AirMouse:
    def __init__(self, cam_width=640, cam_height=480, frame_reduction=200, smoothening=7):
        self.wcam = cam_width
        self.hcam = cam_height
        self.frame_r = frame_reduction
        self.smoothening = smoothening
        
        self.wScr, self.hScr = autopy.screen.size()
        
        self.plocX, self.plocY = 0, 0
        self.clocX, self.clocY = 0, 0 
        
        self.mouse = Controller()
        print(f"Screen size: {self.wScr} x {self.hScr}")

    def airclick(self, img, detector):
        click = []
        
        LmList = detector.findposition(img, draw=False )

        if len(LmList) != 0:
            x1, y1 = LmList[8][1], LmList[8][2]
            print("Index finger position:", x1, y1)

            x2, y2 = LmList[12][1], LmList[12][2]

            cv2.circle(img, (x1, y1), 5, (255, 0, 0), cv2.FILLED)
            cv2.circle(img, (x2, y2), 5, (255, 0, 0), cv2.FILLED)

            fingers = detector.fingersUp()
            cv2.rectangle(img, (self.frame_r, self.frame_r), (self.wcam - self.frame_r, self.hcam - self.frame_r), (255, 0, 255), 2)

            if fingers[1] == 1:
                
                x3 = np.interp(x1, (self.frame_r, self.wcam - self.frame_r), (0, self.wScr))
                y3 = np.interp(y1, (self.frame_r, self.hcam - self.frame_r), (0, self.hScr))

                self.clocX = self.plocX + (x3 - self.plocX) / self.smoothening
                self.clocY = self.plocY + (y3 - self.plocY) / self.smoothening
                print("Moving to:", self.wScr - self.clocX, self.clocY)

                self.mouse.position = (self.wScr - self.clocX, self.clocY)
                cv2.circle(img, (x1, y1), 5, (255, 0, 255), cv2.FILLED)
                self.plocX, self.plocY = self.clocX, self.clocY

                if fingers[2] == 1:
                    distance = math.hypot(x1 - x2, y1 - y2)
                    if distance < 20:
                        self.mouse.click(Button.left, 1)
                        time.sleep(0.2)
        return click

def main():
    cap = cv2.VideoCapture(0)
    detector = OD.handDetector()
    air_mouse = AirMouse()
    cap.set(3, 640) 
    cap.set(4, 480)
    while True:
        success, img = cap.read()
        img = detector.findHands(img)
        click = air_mouse.airclick(img, detector)
        

        if success:
            cv2.imshow("Image", img)
            if cv2.waitKey(1) == 27: 
                break
if __name__ == "__main__":
     main() 