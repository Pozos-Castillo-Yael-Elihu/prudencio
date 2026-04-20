#ifndef SENSOR_MANAGER_H
#define SENSOR_MANAGER_H

#include <Arduino.h>

struct SensorData {
    float distanceCm;
    int lineLeft;
    int lineCenter;
    int lineRight;
    float batteryVoltage;
    int lightLevel;
    float temperature;
};

class SensorManager {
private:
    uint8_t _trigPin;
    uint8_t _echoPin;
    uint8_t _lineLeftPin;
    uint8_t _lineCenterPin;
    uint8_t _lineRightPin;
    uint8_t _batteryPin;
    uint8_t _lightPin;
    uint8_t _tempPin;

    long _measureDistance();

public:
    SensorManager(
        uint8_t trigPin, uint8_t echoPin,
        uint8_t lineLeft, uint8_t lineCenter, uint8_t lineRight
    );
    
    void setEnvironmentPins(uint8_t battery, uint8_t light, uint8_t temp);
    void begin();
    
    SensorData readAll();
    float getDistance();
    bool isLineDetected();
};

#endif
