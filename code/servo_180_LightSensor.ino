#include <Servo.h>

Servo myservo;

int sensorPin = 2;
String inputString = "";

bool running = false;
int homeAngle = 94;

void setup() {
  Serial.begin(9600);

  myservo.attach(9);
  pinMode(sensorPin, INPUT);

  myservo.write(homeAngle);

  Serial.println("READY");
}

void loop() {
  readSerial();

  if (running) {
    moveServo(homeAngle);
    printSensorForTime(5000);

    while (running) {
      Serial.println("START CYCLE");

      moveServo(0);
      printSensorForTime(500);

      int sensorState = digitalRead(sensorPin);

      if (sensorState == LOW) {
        Serial.println("LIGHT detected");
        printSensorForTime(1000);

        moveServo(homeAngle);
        Serial.println("END CYCLE");

        printSensorForTime(1000);
      } else {
        Serial.println("DARK detected");
        printSensorForTime(1000);
      }

      readSerial();
    }
  }
}

void readSerial() {
  while (Serial.available()) {
    char c = Serial.read();

    if (c == '\n' || c == '\r') {
      if (inputString.length() > 0) {
        processCommand(inputString);
        inputString = "";
      }
    } else {
      inputString += c;
    }
  }
}

void processCommand(String cmd) {
  cmd.trim();

  if (cmd == "go") {
    running = true;
    Serial.println("GO");
  }

  else if (cmd == "stop") {
    running = false;
    Serial.println("STOP");
  }

  else if (cmd.startsWith("+") || cmd.startsWith("-")) {
    int current = myservo.read();
    int delta = cmd.toInt();
    int newAngle = constrain(current + delta, 0, 180);
    moveServo(newAngle);
  }

  else {
    int angle = constrain(cmd.toInt(), 0, 180);
    moveServo(angle);
  }
}

void moveServo(int angle) {
  myservo.write(angle);

  Serial.print("ANGLE: ");
  Serial.println(angle);
}

void printSensorForTime(unsigned long duration) {
  unsigned long startTime = millis();

  while (millis() - startTime < duration) {
    readSerial();

    if (!running) {
      return;
    }

    int sensorState = digitalRead(sensorPin);

    Serial.print("RAW: ");
    Serial.print(sensorState);
    Serial.print(" | ");

    if (sensorState == LOW) {
      Serial.println("LIGHT");
    } else {
      Serial.println("DARK");
    }

    delay(1000);
  }
}
