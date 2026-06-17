import time
import cv2
import numpy as np
import speech_recognition as sr
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
from tensorflow.keras.preprocessing.image import img_to_array

# ====== 設定區 ======
# 你可以改成 18：筆電麥克風陣列
# 或 21：你的 A40Pro ANC 耳機麥克風
MIC_INDEX = None

CHINESE_PASSWORD = "芝麻開門"
ENGLISH_PASSWORD = "open door"

FACE_PROTO = "models/face_detector/deploy.prototxt"
FACE_MODEL = "models/face_detector/res10_300x300_ssd_iter_140000.caffemodel"
MASK_MODEL = "models/mask_detector.model"


def recognize_once(language="en-US"):
    recognizer = sr.Recognizer()

    if MIC_INDEX is None:
        microphone = sr.Microphone()
    else:
        microphone = sr.Microphone(device_index=MIC_INDEX)

    try:
        with microphone as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("Listening...")
            audio = recognizer.listen(source, timeout=8, phrase_time_limit=5)

        text = recognizer.recognize_google(audio, language=language)
        return text

    except sr.WaitTimeoutError:
        print("Listening timeout.")
        return ""

    except sr.UnknownValueError:
        print("Unable to recognize speech.")
        return ""

    except sr.RequestError as e:
        print("Google API error:", e)
        return ""

    except Exception as e:
        print("Microphone error:", e)
        return ""


def choose_language():
    print("請說 Chinese 或 English 選擇語言")
    text = recognize_once(language="en-US")
    print("Language result:", text)

    text_lower = text.lower()

    if "chinese" in text_lower:
        return "chinese"

    if "english" in text_lower:
        return "english"

    print("沒有辨識到語言，請重新執行")
    return None


def check_password(mode):
    if mode == "chinese":
        print("請說中文密碼：芝麻開門")
        text = recognize_once(language="zh-TW")
        print("Chinese password result:", text)

        if text.strip() == CHINESE_PASSWORD:
            print("中文密碼正確")
            return True

    elif mode == "english":
        print("請說英文密碼：Open Door")
        text = recognize_once(language="en-US")
        print("English password result:", text)

        if text.strip().lower() == ENGLISH_PASSWORD:
            print("英文密碼正確")
            return True

    print("密碼錯誤")
    return False


def detect_mask_10_seconds():
    print("[INFO] Loading face detector...")
    faceNet = cv2.dnn.readNet(FACE_PROTO, FACE_MODEL)

    print("[INFO] Loading mask detector...")
    maskNet = load_model(MASK_MODEL)

    print("[INFO] Starting camera...")
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        raise RuntimeError("Cannot open webcam. Try changing VideoCapture(0) to VideoCapture(1).")

    start_time = time.time()
    final_result = "none"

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

                mask, withoutMask = maskNet.predict(face, verbose=0)[0]

                if mask > withoutMask:
                    label = f"Mask: {mask * 100:.2f}%"
                    color = (0, 255, 0)
                    final_result = "mask"
                else:
                    label = f"No Mask: {withoutMask * 100:.2f}%"
                    color = (0, 0, 255)
                    final_result = "no_mask"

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

        cv2.imshow("AI DoorLock - Mask Detection", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

        if time.time() - start_time > 10:
            break

    cap.release()
    cv2.destroyAllWindows()

    return final_result


def main():
    mode = choose_language()

    if mode is None:
        return

    password_ok = check_password(mode)

    if not password_ok:
        print("登入失敗：密碼錯誤")
        print("模擬傳送 Arduino：c")
        return

    result = detect_mask_10_seconds()

    if result == "mask":
        print("辨識結果：有戴口罩，可以開門")
        print("模擬傳送 Arduino：a")
    elif result == "no_mask":
        print("辨識結果：未戴口罩，不開門並啟動蜂鳴器")
        print("模擬傳送 Arduino：b")
    else:
        print("10 秒內未偵測到有效人臉，回到待機")
        print("模擬傳送 Arduino：c")


if __name__ == "__main__":
    main()