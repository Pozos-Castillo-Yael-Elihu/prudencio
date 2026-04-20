#include "config.h"

void setupSensors() {
    pinMode(SENSOR_LINE_PIN, INPUT);
    pinMode(SENSOR_DISTANCE_PIN, INPUT);
}

void readSensors() {
    int lineValue = analogRead(SENSOR_LINE_PIN);
    int distanceValue = analogRead(SENSOR_DISTANCE_PIN);

    // Envía los valores por Serial en formato clave:valor
    Serial.print("LINE:");
    Serial.print(lineValue);
    Serial.print(",DIST:");
    Serial.println(distanceValue);
}