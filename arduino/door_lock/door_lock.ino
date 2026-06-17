int Key = 5;      // D5：繼電器 / 電磁鎖，低電位觸發
int Voice = 6;    // D6：蜂鳴器
char Keystatus;

const unsigned long LOCK_OPEN_TIME = 5000;   // 開鎖 5 秒
const unsigned long WARNING_TIME = 5000;     // 蜂鳴器叫 5 秒

void setup() {
  Serial.begin(9600);

  pinMode(Key, OUTPUT);
  pinMode(Voice, OUTPUT);

  // 低電位觸發繼電器：HIGH = 關閉，LOW = 開啟
  digitalWrite(Key, HIGH);
  digitalWrite(Voice, LOW);

  Serial.println("System ready. Type a / b / c.");
}

void loop() {
  if (Serial.available()) {
    Keystatus = Serial.read();

    if (Keystatus == '\n' || Keystatus == '\r') {
      return;
    }

    // a：戴口罩，開鎖 5 秒
    if (Keystatus == 'a') {
      digitalWrite(Voice, LOW);

      Serial.println("a: open 5 sec");
      digitalWrite(Key, LOW);
      delay(LOCK_OPEN_TIME);
      digitalWrite(Key, HIGH);
      Serial.println("auto close");
    }

    // b：未戴口罩，不開門，蜂鳴器叫 5 秒
    else if (Keystatus == 'b') {
      digitalWrite(Key, HIGH);

      Serial.println("b: warning 5 sec");
      digitalWrite(Voice, HIGH);
      delay(WARNING_TIME);
      digitalWrite(Voice, LOW);
      Serial.println("warning stop");
    }

    // c：全部關閉
    else if (Keystatus == 'c') {
      digitalWrite(Key, HIGH);
      digitalWrite(Voice, LOW);
      Serial.println("c: close");
    }
  }
}