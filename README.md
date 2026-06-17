# AI Voice and Mask Recognition Door Lock

這是一個結合語音辨識、口罩辨識與 Arduino 門鎖控制的 AIoT 專題。Python 端負責語音密碼與攝影機影像辨識，判斷結果後透過 USB Serial 傳送 `a / b / c` 指令給 Arduino，Arduino 再控制繼電器門鎖與警示蜂鳴器。

## 專案流程

```text
使用者選擇語言
-> 說出中文或英文密碼
-> 密碼正確後啟動口罩辨識
   -> 有戴口罩：送出 a，門鎖開啟 5 秒後自動關閉
   -> 未戴口罩：送出 b，蜂鳴器警示 5 秒
-> 密碼錯誤或辨識失敗：送出 c，保持關閉
```

## Repository Structure

```text
AI_DoorLock/
├── README.md
├── requirements.txt
├── src/
│   ├── main_with_arduino.py
│   ├── main_no_arduino.py
│   ├── test_mask_detection.py
│   └── test_speech.py
├── arduino/
│   ├── door_lock_demo.ino
│   └── door_lock/
│       └── door_lock.ino
└── models/
    ├── face_detector/
    │   ├── deploy.prototxt
    │   └── res10_300x300_ssd_iter_140000.caffemodel
    └── mask_detector.model
```

> `mask_detector.model` 是口罩辨識模型檔，專案中已用 `.gitignore` 排除 `*.model`。若要執行完整系統，請自行將模型放到 `models/mask_detector.model`。

## 功能對照

| Serial 指令 | Python 判斷結果 | Arduino 動作 |
| --- | --- | --- |
| `a` | 密碼正確且有戴口罩 | 開啟門鎖 5 秒後自動關閉 |
| `b` | 密碼正確但未戴口罩 | 蜂鳴器警示 5 秒 |
| `c` | 密碼錯誤、辨識失敗或結束程式 | 關閉門鎖與蜂鳴器 |

## Hardware

- Arduino UNO
- 5V relay module
- 12V solenoid door lock
- 12V power supply
- 5V active buzzer
- USB A-B cable
- Webcam
- Microphone
- Jumper wires / breadboard

## Wiring

### Arduino

| Module | Arduino Pin |
| --- | --- |
| Relay IN | D5 |
| Relay VCC | 5V |
| Relay GND | GND |
| Buzzer + | D6 |
| Buzzer - | GND |

### 12V Door Lock

```text
12V power supply positive -> relay COM
relay NO -> solenoid lock positive
solenoid lock negative -> 12V power supply negative
```

注意：12V 電源不要直接接到 Arduino 腳位。Arduino 只控制繼電器訊號，門鎖由獨立 12V 電源供電。

## Installation

建議使用 Anaconda 建立 Python 3.9 環境：

```cmd
conda create -n ai_doorlock python=3.9 -y
conda activate ai_doorlock
pip install -r requirements.txt
conda install -c conda-forge pyaudio -y
```

`pyaudio` 在 Windows 上常見安裝失敗，因此建議用 conda-forge 安裝。

## Model Files

執行前請確認模型檔位置如下：

```text
models/
├── face_detector/
│   ├── deploy.prototxt
│   └── res10_300x300_ssd_iter_140000.caffemodel
└── mask_detector.model
```

Face detector 使用 OpenCV DNN SSD 模型。`mask_detector.model` 請放在上述路徑，程式會由 `src/main_with_arduino.py` 自動讀取。

## Arduino Setup

1. 開啟 Arduino IDE。
2. 載入 `arduino/door_lock_demo.ino`。
3. 選擇 `Tools -> Board -> Arduino Uno`。
4. 選擇正確的 `Tools -> Port -> COMx`。
5. 上傳程式到 Arduino UNO。
6. 上傳完成後關閉 Arduino IDE 的 Serial Monitor，避免 Python 無法使用同一個 COM port。

## Python Setup

先查看 Arduino 連接埠：

```cmd
python -m serial.tools.list_ports
```

接著在 `src/main_with_arduino.py` 修改：

```python
ARDUINO_PORT = "COM5"
```

執行完整系統：

```cmd
conda activate ai_doorlock
python src/main_with_arduino.py
```

若只想測試不連 Arduino 的流程，可執行：

```cmd
python src/main_no_arduino.py
```

也可以單獨測試口罩辨識或語音辨識：

```cmd
python src/test_mask_detection.py
python src/test_speech.py
```

## Demo Flow

1. 執行 Python 主程式。
2. 說出 `Chinese` 或 `English` 選擇語言。
3. 依選擇說出對應密碼。
4. 密碼正確後啟動攝影機進入口罩辨識。
5. 有戴口罩時，Python 傳送 `a` 給 Arduino，門鎖開啟 5 秒。
6. 未戴口罩時，Python 傳送 `b` 給 Arduino，蜂鳴器警示 5 秒。
7. 密碼錯誤或程式結束時，Python 傳送 `c` 給 Arduino。

## Troubleshooting

### PermissionError: Access is denied

代表 Arduino COM port 被其他程式占用。請關閉 Arduino IDE Serial Monitor 或其他正在使用該 COM port 的程式，再重新執行 Python。

### TensorFlow CUDA / cuDNN Error

如果沒有設定 GPU 環境，可直接使用 CPU 執行。此專題不一定需要 GPU。

### Door Lock Does Not Open

請確認：

- Arduino D5 已接到 relay IN。
- Relay VCC / GND 已接 Arduino 5V / GND。
- 12V 電源已接 relay COM。
- Relay NO 已接 solenoid lock positive。
- Solenoid lock negative 已接 12V power supply negative。

### Buzzer Does Not Sound

請確認 buzzer 正極接 Arduino D6，負極接 Arduino GND，且使用的是 5V active buzzer。

## Project Summary

本專題展示 Python AI 辨識與 Arduino 硬體控制的整合流程，包含語音輸入、密碼驗證、影像辨識、Serial 通訊、繼電器控制與警示輸出，適合作為 AIoT、智慧門禁或嵌入式系統整合專題。
