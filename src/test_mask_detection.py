import cv2
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
from tensorflow.keras.preprocessing.image import img_to_array

FACE_PROTO = "models/face_detector/deploy.prototxt"
FACE_MODEL = "models/face_detector/res10_300x300_ssd_iter_140000.caffemodel"
MASK_MODEL = "models/mask_detector.model"

print("[INFO] Loading face detector...")
faceNet = cv2.dnn.readNet(FACE_PROTO, FACE_MODEL)

print("[INFO] Loading mask detector...")
maskNet = load_model(MASK_MODEL)

print("[INFO] Starting camera...")
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    raise RuntimeError("Cannot open webcam. Try changing VideoCapture(0) to VideoCapture(1).")

while True:
    ret, frame = cap.read()
    if not ret:
        print("Cannot read frame.")
        break

    h, w = frame.shape[:2]

    blob = cv2.dnn.blobFromImage(
        frame,
        1.0,
        (300, 300),
        (104.0, 177.0, 123.0)
    )

    faceNet.setInput(blob)
    detections = faceNet.forward()

    for i in range(0, detections.shape[2]):
        confidence = detections[0, 0, i, 2]

        if confidence > 0.5:
            box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
            startX, startY, endX, endY = box.astype("int")

            startX = max(0, startX)
            startY = max(0, startY)
            endX = min(w - 1, endX)
            endY = min(h - 1, endY)

            face = frame[startY:endY, startX:endX]

            if face.size == 0:
                continue

            face = cv2.cvtColor(face, cv2.COLOR_BGR2RGB)
            face = cv2.resize(face, (224, 224))
            face = img_to_array(face)
            face = preprocess_input(face)
            face = np.expand_dims(face, axis=0)

            prediction = maskNet.predict(face, verbose=0)[0]
            mask, withoutMask = prediction

            if mask > withoutMask:
                label = f"Mask: {mask * 100:.2f}%"
            else:
                label = f"No Mask: {withoutMask * 100:.2f}%"

            color = (0, 255, 0) if mask > withoutMask else (0, 0, 255)

            cv2.putText(
                frame,
                label,
                (startX, startY - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                color,
                2
            )
            cv2.rectangle(frame, (startX, startY), (endX, endY), color, 2)

    cv2.imshow("Mask Detection Test", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()