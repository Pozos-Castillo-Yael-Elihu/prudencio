#include "SensorManager.h"

SensorManager::SensorManager(
    uint8_t trigPin, uint8_t echoPin,
    uint8_t lineLeft, uint8_t lineCenter, uint8_t lineRight
) {
    _trigPin = trigPin;
    _echoPin = echoPin;
    _lineLeftPin = lineLeft;
    _lineCenterPin = lineCenter;
    _lineRightPin = lineRight;
    
    // Defaults for optional pins
    _batteryPin = 0;
    _lightPin = 0;
    _tempPin = 0;
}

void SensorManager::setEnvironmentPins(uint8_t battery, uint8_t light, uint8_t temp) {
    _batteryPin = battery;
    _lightPin = light;
    _tempPin = temp;
}

void SensorManager::begin() {
    pinMode(_trigPin, OUTPUT);
    pinMode(_echoPin, INPUT);
    
    pinMode(_lineLeftPin, INPUT);
    pinMode(_lineCenterPin, INPUT);
    pinMode(_lineRightPin, INPUT);
    
    if (_curr_batteryPin > 0) pinMode(_batteryPin, INPUT);
    // Analog input pins don't strictly need pinMode(INPUT)
}

long SensorManager::_measureDistance() {
    // Secuencia de trigger HC-SR04
    digitalWrite(_trigPin, LOW);
    delayMicroseconds(2);
    digitalWrite(_trigPin, HIGH);
    delayMicroseconds(10);
    digitalWrite(_trigPin, LOW);
    
    long duration = pulseIn(_echoPin, HIGH, 30000); // 30ms timeout (~5m)
    if (duration == 0) return -1;
    
    return duration * 0.034 / 2; // cm
}

float SensorManager::getDistance() {
    long dist = _measureDistance();
    return (dist < 0) ? 999.0 : (float)dist;
}

SensorData SensorManager::readAll() {
    SensorData data;
    data.distanceCm = getDistance();
    data.lineLeft = analogRead(_lineLeftPin);
    data.lineCenter = analogRead(_lineCenterPin);
    data.lineRight = analogRead(_lineRightPin);
    
    if (_batteryPin > 0) {
        // Conversión básica de voltaje
        int raw = analogRead(_batteryPin);
        data.batteryVoltage = (raw * 5.0 / 1024.0) * 2.0; // Asumiendo divisor resistivo 1:1
    } else {
        data.batteryVoltage = 0;
    }
    
    if (_lightPin > 0) data.lightLevel = analogRead(_lightPin);
    if (_tempPin > 0) {
        // LM35 conversion standard (10mV/C)
        int raw = analogRead(_tempPin);
        float mv = (raw * 5000.0) / 1024.0;
        data.temperature = mv / 10.0;
    }
    
    return data;
}

bool SensorManager::isLineDetected() {
    // Umbral simple para detección de línea negra sobre blanco
    const int THRESHOLD = 500;
    return (analogRead(_lineCenterPin) < THRESHOLD) ||
           (analogRead(_lineLeftPin) < THRESHOLD) ||
           (analogRead(_lineRightPin) < THRESHOLD);
}
