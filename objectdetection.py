import cv2
import mediapipe as mp
import time

class handDetector():
     def __init__(self, mode=False, maxHands=2, detectionCon=0.5, trackCon=0.5):
          self.mode = mode
          self.maxHands = maxHands
          self.detectionCon = detectionCon
          self.trackCon = trackCon

          self.mpHands = mp.solutions.hands
          self.hands = self.mpHands.Hands(
            static_image_mode=self.mode,
            max_num_hands=self.maxHands,                           
            min_detection_confidence=self.detectionCon,
            min_tracking_confidence=self.trackCon
          )
          self.mpDraw = mp.solutions.drawing_utils
          self.tipIds = [4, 8 , 12, 16, 20]

     def findHands(self, img, draw=True):
          imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
          self.results = self.hands.process(imgRGB)
          #print(results.multi_hand_landmarks)

          if self.results.multi_hand_landmarks:
               for handLms in self.results.multi_hand_landmarks:
                    if draw:
                         self.mpDraw.draw_landmarks(img, handLms, self.mpHands.HAND_CONNECTIONS)
          return img
     
     def findposition(self, img, handNo=0, draw=True):
          self.LmList = []
          if self.results.multi_hand_landmarks:
               myhand = self.results.multi_hand_landmarks[handNo]
               for id, Lm in enumerate(myhand.landmark):
                    h, w, c = img.shape
                    cx, cy = int (Lm.x * w), int(Lm.y * h)
                    self.LmList.append([id, cx, cy])
                    if draw:
                         cv2.circle(img, (cx, cy), 10, (255, 0 , 255), cv2.FILLED)
          return self.LmList

     def fingersUp(self):
          fingers = []
          if not hasattr(self, 'LmList') or len(self.LmList) < 21:
               return [0, 0, 0, 0, 0]

          if self.LmList[self.tipIds[0]][1] > self.LmList[self.tipIds[0] - 1][1]:
               fingers.append(1)
          else:
               fingers.append(0)
          for id in range (1, 5):
               if self.LmList[self.tipIds[id]][2] < self.LmList[self.tipIds[id] - 2][2] - 10:
                    fingers.append(1)
               else:
                    fingers.append(2)
          return fingers

def main():
     ptime = 0
     ctime = 0
     cap = cv2.VideoCapture(0)
     detector = handDetector()
     while True:
          success, img = cap.read()
          img = detector.findHands(img)
          Lmlist = findposition(img)
          ctime = time.time()
          fps = 1/(ctime - ptime)
          ptime = ctime

          cv2.putText(img, str(int(fps)), (10,70), cv2.FONT_HERSHEY_PLAIN, 3,
                              (255, 0, 255), 3)

          cv2.imshow("Image", img)
          cv2.waitKey(1)


if __name__ == "__main__":
     main()