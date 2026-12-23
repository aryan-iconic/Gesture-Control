import cv2
import time 
import numpy as np
import objectdetection as OD
import math
import autopy


def backscreen(img, detector):
    back = []
    LmList = detector.findposition(img, draw=False)
    if len(LmList) != 0:
        index_folded = LmList[8][2] > LmList[6][2]   
        middle_folded = LmList[12][2] > LmList[10][2]
        ring_folded = LmList[16][2] > LmList[14][2]
        pinky_folded = LmList[20][2] > LmList[18][2]
        
        if index_folded and middle_folded and ring_folded and pinky_folded:
            True
            print("fest")
        return back

def main():
    cap = cv2.VideoCapture(0)
    detector = OD.handDetector()
    while True:
        success, img = cap.read()
        img = detector.findHands(img)
        back = backscreen(img, detector)
    
                
        if success:
            cv2.imshow("image", img)
            if cv2.waitKey(1) == 27: 
                break
if __name__ == "__main__":
     main()