#include "config.h"
#include <Servo.h>

Servo servo;
int currentServoAngle = SERVO_ANGLE;

void setupServos() {
    servo.attach(SERVO_PIN);
    servo.write(currentServoAngle); // Posición inicial
}

void controlServos() {
    // Ejemplo: Mover servo a un ángulo almacenado en currentServoAngle
    servo.write(currentServoAngle);
}

// Permite actualizar el ángulo desde comunicación
void setServoAngle(int angle) {
    currentServoAngle = constrain(angle, 0, 180);
    servo.write(currentServoAngle);
}