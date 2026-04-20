#include <Servo.h>

#define SERVO_LEFT_PIN 9
#define SERVO_RIGHT_PIN 10

Servo servoLeft;
Servo servoRight;

int angleLeft = 90;   // Ángulo inicial
int angleRight = 90;  // Ángulo inicial

void setup() {
  Serial.begin(9600);
  servoLeft.attach(SERVO_LEFT_PIN);
  servoRight.attach(SERVO_RIGHT_PIN);
  servoLeft.write(angleLeft);
  servoRight.write(angleRight);
  Serial.println("Servo steering ready. Use commands: L:<angle> R:<angle>");
}

void loop() {
  if (Serial.available()) {
    String input = Serial.readStringUntil('\n');
    input.trim();
    if (input.startsWith("L:")) {
      angleLeft = constrain(input.substring(2).toInt(), 0, 180);
      servoLeft.write(angleLeft);
      Serial.print("Left servo: "); Serial.println(angleLeft);
    } else if (input.startsWith("R:")) {
      angleRight = constrain(input.substring(2).toInt(), 0, 180);
      servoRight.write(angleRight);
      Serial.print("Right servo: "); Serial.println(angleRight);
    } else {
      Serial.println("Invalid command. Use L:<angle> or R:<angle>");
    }
  }
}