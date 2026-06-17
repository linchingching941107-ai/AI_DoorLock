import speech_recognition as sr

recognizer = sr.Recognizer()
microphone = sr.Microphone()

print("Available microphones:")
for i, name in enumerate(sr.Microphone.list_microphone_names()):
    print(i, name)

print("\n請開始說話，建議先說：Chinese 或 English")

with microphone as source:
    recognizer.adjust_for_ambient_noise(source)
    print("Listening...")
    audio = recognizer.listen(source)

try:
    text = recognizer.recognize_google(audio, language="en-US")
    print("English result:", text)
except Exception as e:
    print("English failed:", e)

try:
    text = recognizer.recognize_google(audio, language="zh-TW")
    print("Chinese result:", text)
except Exception as e:
    print("Chinese failed:", e)