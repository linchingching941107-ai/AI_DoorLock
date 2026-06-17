int Key = 5;      // D5: relay / solenoid lock control
int Voice = 6;    // D6: active buzzer
char Keystatus;

const unsigned long LOCK_OPEN_TIME = 5000;   // open for 5 seconds
const unsigned long WARNING_TIME = 5000;     // warning for 5 seconds

void setup() {
  Serial.begin(9600);

  pinMode(Key, OUTPUT);
  pinMode(Voice, OUTPUT);

  // Relay module is active-low: HIGH = closed, LOW = open.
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

    // a: password passed and mask detected, open lock for 5 seconds.
    if (Keystatus == 'a') {
      digitalWrite(Voice, LOW);

      Serial.println("a: open 5 sec");
      digitalWrite(Key, LOW);
      delay(LOCK_OPEN_TIME);
      digitalWrite(Key, HIGH);
      Serial.println("auto close");
    }

    // b: password passed but no mask, trigger buzzer for 5 seconds.
    else if (Keystatus == 'b') {
      digitalWrite(Key, HIGH);

      Serial.println("b: warning 5 sec");
      digitalWrite(Voice, HIGH);
      delay(WARNING_TIME);
      digitalWrite(Voice, LOW);
      Serial.println("warning stop");
    }

    // c: close lock and stop warning.
    else if (Keystatus == 'c') {
      digitalWrite(Key, HIGH);
      digitalWrite(Voice, LOW);
      Serial.println("c: close");
    }
  }
}
