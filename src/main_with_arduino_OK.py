import cv2
import numpy as np
import tensorflow as tf
import speech_recognition as sr
import serial
import time
import os


# =========================
# Arduino 設定
# =========================
ARDUINO_PORT = "COM5"   # 改成你的 Arduino COM，例如 COM3 / COM4 / COM5
BAUD_RATE = 9600

try:
    arduino = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"[INFO] Arduino connected on {ARDUINO_PORT}")
except Exception as e:
    arduino = None
    print("[WARNING] Arduino connection failed:", e)
    print("[WARNING] 程式會繼續跑，但不會真的傳送 a/b/c")


def send_to_arduino(cmd):
    """
    cmd:
    a = 戴口罩，開門
    b = 未戴口罩，蜂鳴器警示
    c = 關閉 / 待機
    """
    if arduino is not None:
        arduino.write(cmd.encode())
        time.sleep(0.1)
        print(f"已傳送 Arduino：{cmd}")
    else:
        print(f"模擬傳送 Arduino：{cmd}")


# =========================
# 路徑設定
# =========================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FACE_PROTO = os.path.join(BASE_DIR, "models", "face_detector", "deploy.prototxt")
FACE_MODEL = os.path.join(BASE_DIR, "models", "face_detector", "res10_300x300_ssd_iter_140000.caffemodel")
MASK_MODEL = os.path.join(BASE_DIR, "models", "mask_detector.model")


# =========================
# 語音辨識設定
# =========================
MIC_INDEX = None
CHINESE_PASSWORD = "芝麻開門"
ENGLISH_PASSWORD = "open door"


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


# =========================
# 口罩辨識
# =========================
def detect_mask_and_send():
    print("[INFO] Loading face detector...")
    face_net = cv2.dnn.readNet(FACE_PROTO, FACE_MODEL)

    print("[INFO] Loading mask detector...")
    mask_net = tf.keras.models.load_model(MASK_MODEL)

    print("[INFO] Starting camera...")
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("[ERROR] Camera cannot be opened.")
        send_to_arduino("c")
        return

    start_time = time.time()
    final_result = None

    while True:
        ret, frame = cap.read()

        if not ret:
            print("[ERROR] Cannot read camera frame.")
            break

        h, w = frame.shape[:2]

        blob = cv2.dnn.blobFromImage(
            frame,
            1.0,
            (300, 300),
            (104.0, 177.0, 123.0)
        )

        face_net.setInput(blob)
        detections = face_net.forward()

        detected_any_face = False

        for i in range(0, detections.shape[2]):
            confidence = detections[0, 0, i, 2]

            if confidence > 0.5:
                detected_any_face = True

                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                startX, startY, endX, endY = box.astype("int")

                startX = max(0, startX)
                startY = max(0, startY)
                endX = min(w - 1, endX)
                endY = min(h - 1, endY)

                face = frame[startY:endY, startX:endX]

                if face.size == 0:
                    continue

                face_rgb = cv2.cvtColor(face, cv2.COLOR_BGR2RGB)
                face_rgb = cv2.resize(face_rgb, (224, 224))
                face_rgb = face_rgb.astype("float32") / 255.0
                face_rgb = np.expand_dims(face_rgb, axis=0)

                preds = mask_net.predict(face_rgb, verbose=0)[0]
                mask_prob, without_mask_prob = preds

                if mask_prob > without_mask_prob:
                    label = f"Mask: {mask_prob * 100:.2f}%"
                    color = (0, 255, 0)
                    final_result = "mask"
                else:
                    label = f"No Mask: {without_mask_prob * 100:.2f}%"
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

                cv2.rectangle(
                    frame,
                    (startX, startY),
                    (endX, endY),
                    color,
                    2
                )

        if not detected_any_face:
            cv2.putText(
                frame,
                "No face detected",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 255),
                2
            )

        cv2.imshow("Mask Detection", frame)

        # 辨識 10 秒，或按 q 離開
        if time.time() - start_time > 10:
            break

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

    if final_result == "mask":
        print("辨識結果：戴口罩，開門")
        send_to_arduino("a")

    elif final_result == "no_mask":
        print("辨識結果：未戴口罩，不開門並啟動蜂鳴器")
        send_to_arduino("b")

    else:
        print("辨識結果：沒有偵測到人臉，維持關閉")
        send_to_arduino("c")


# =========================
# 主流程
# =========================
def main():
    print("======================================")
    print("AI 幫你停看聽 - 影音辨識門鎖")
    print("======================================")

    print("\n請說 Chinese 或 English 選擇語言")
    language_result = recognize_once(language="en-US")
    print("Language result:", language_result)

    language_result_lower = language_result.lower()

    # 中文模式
    if "chinese" in language_result_lower:
        print("請說中文密碼：芝麻開門")
        password_result = recognize_once(language="zh-TW")
        print("Chinese password result:", password_result)

        if CHINESE_PASSWORD in password_result:
            print("中文密碼正確")
            detect_mask_and_send()
        else:
            print("中文密碼錯誤")
            send_to_arduino("c")

    # 英文模式
    elif "english" in language_result_lower:
        print("請說英文密碼：Open Door")
        password_result = recognize_once(language="en-US")
        print("English password result:", password_result)

        if ENGLISH_PASSWORD in password_result.lower():
            print("英文密碼正確")
            detect_mask_and_send()
        else:
            print("英文密碼錯誤")
            send_to_arduino("c")

    else:
        print("沒有辨識到 Chinese 或 English")
        send_to_arduino("c")

    print("\n流程結束，程式停止。")
    send_to_arduino("c")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n程式中止")
        send_to_arduino("c")
        if arduino is not None:
            arduino.close()