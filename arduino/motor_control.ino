#include "config.h"

// Variables para el estado de los motores
int currentMotorSpeed = MOTOR_SPEED;

void setupMotors() {
    pinMode(MOTOR_LEFT_PIN, OUTPUT);
    pinMode(MOTOR_RIGHT_PIN, OUTPUT);
    stopMotors();
}

void controlMotors() {
    // Por defecto, avanzar. Modifica según comandos recibidos.
    analogWrite(MOTOR_LEFT_PIN, currentMotorSpeed);
    analogWrite(MOTOR_RIGHT_PIN, currentMotorSpeed);
}

void stopMotors() {
    analogWrite(MOTOR_LEFT_PIN, 0);
    analogWrite(MOTOR_RIGHT_PIN, 0);
}