#include <Servo.h>
// #include <Adafruit_GFX.h> // Descomenta si usas una pantalla compatible
// #include <Adafruit_GC9A01A.h> // Ejemplo para pantalla circular GC9A01

#define SERVO_JAW_PIN 6
#define SERVO_HEAD_PIN 7
#define BUZZER_PIN 8

Servo servoJaw;
Servo servoHead;

int jawAngle = 90;
int headAngle = 90;

void setup() {
  Serial.begin(9600);
  servoJaw.attach(SERVO_JAW_PIN);
  servoHead.attach(SERVO_HEAD_PIN);
  servoJaw.write(jawAngle);
  servoHead.write(headAngle);
  pinMode(BUZZER_PIN, OUTPUT);
  // Inicializa pantalla aquí si la usas
  Serial.println("Robot unit ready. Use J:<angle>, H:<angle>, BEEP");
}

void loop() {
  if (Serial.available()) {
    String input = Serial.readStringUntil('\n');
    input.trim();
    if (input.startsWith("J:")) {
      jawAngle = constrain(input.substring(2).toInt(), 0, 180);
      servoJaw.write(jawAngle);
      Serial.print("Jaw servo: "); Serial.println(jawAngle);
    } else if (input.startsWith("H:")) {
      headAngle = constrain(input.substring(2).toInt(), 0, 180);
      servoHead.write(headAngle);
      Serial.print("Head servo: "); Serial.println(headAngle);
    } else if (input == "BEEP") {
      tone(BUZZER_PIN, 1000, 200);
      Serial.println("Beep!");
    } else {
      Serial.println("Invalid command. Use J:<angle>, H:<angle>, BEEP");
    }
  }
  // Aquí puedes agregar lógica para la pantalla, sensores, etc.
}