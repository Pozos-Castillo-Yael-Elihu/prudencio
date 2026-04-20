#include "config.h"

// Inicializa la comunicación serie
void setupCommunication() {
    Serial.begin(9600);
    while (!Serial) { ; } // Espera a que el puerto serie esté listo (opcional para algunos Arduinos)
    Serial.println("COMM:READY");
}

// Procesa comandos recibidos por Serial
void handleCommunication() {
    if (Serial.available() > 0) {
        String input = Serial.readStringUntil('\n');
        input.trim();

        if (input.startsWith("MOTOR:")) {
            int speed = input.substring(6).toInt();
            if (speed < 0 || speed > 255) {
                Serial.println("ERROR:INVALID_MOTOR_SPEED");
            } else {
                currentMotorSpeed = constrain(speed, 0, 255);
                Serial.println("ACK:MOTOR");
            }
        } else if (input.startsWith("SERVO:")) {
            int angle = input.substring(6).toInt();
            if (angle < 0 || angle > 180) {
                Serial.println("ERROR:INVALID_SERVO_ANGLE");
            } else {
                setServoAngle(angle);
                Serial.println("ACK:SERVO");
            }
        } else if (input == "STOP") {
            stopMotors();
            Serial.println("ACK:STOP");
        } else if (input == "PING") {
            Serial.println("PONG");
        } else if (input.startsWith("BUZZER:")) {
            int duration = input.substring(7).toInt();
            if (duration <= 0 || duration > 2000) {
                Serial.println("ERROR:INVALID_BUZZER_DURATION");
            } else {
                tone(BUZZER_PIN, 1000, duration);
                Serial.println("ACK:BUZZER");
            }
        } else if (input.startsWith("LED:")) {
            // Control de LED: LED:ON o LED:OFF
            String state = input.substring(4);
            state.trim();
            if (state == "ON") {
                digitalWrite(LED_PIN, HIGH);
                Serial.println("ACK:LED_ON");
            } else if (state == "OFF") {
                digitalWrite(LED_PIN, LOW);
                Serial.println("ACK:LED_OFF");
            } else {
                Serial.println("ERROR:INVALID_LED_COMMAND");
            }
        } else if (input == "READ:SENSORS") {
            // Devuelve valores de sensores conectados
            int distance = readDistanceSensor(); // Implementa esta función según tu hardware
            int line = readLineSensor();         // Implementa esta función según tu hardware
            Serial.print("SENSORS:DISTANCE=");
            Serial.print(distance);
            Serial.print(",LINE=");
            Serial.println(line);
        } else if (input.startsWith("SERVO2:")) {
            // Control de un segundo servo (ejemplo: cabeza)
            int angle = input.substring(7).toInt();
            if (angle < 0 || angle > 180) {
                Serial.println("ERROR:INVALID_SERVO2_ANGLE");
            } else {
                setServo2Angle(angle); // Implementa esta función si tienes un segundo servo
                Serial.println("ACK:SERVO2");
            }
        } else if (input == "BEEP") {
            tone(BUZZER_PIN, 2000, 150);
            Serial.println("ACK:BEEP");
        } else if (input == "GET_STATUS") {
            // Devuelve estado general del robot
            Serial.print("STATUS:MOTOR=");
            Serial.print(currentMotorSpeed);
            Serial.print(",SERVO=");
            Serial.print(currentServoAngle);
            Serial.print(",LED=");
            Serial.println(digitalRead(LED_PIN));
        } else {
            Serial.print("ERROR:UNKNOWN_COMMAND:");
            Serial.println(input);
        }
    }
}