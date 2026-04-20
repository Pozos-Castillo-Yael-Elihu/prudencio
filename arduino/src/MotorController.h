#ifndef MOTOR_CONTROLLER_H
#define MOTOR_CONTROLLER_H

#include <Arduino.h>

class MotorController {
private:
    // Pines Motor Izquierdo (1)
    uint8_t _pinPWM1;
    uint8_t _pinDir1;
    uint8_t _pinEn1;

    // Pines Motor Derecho (2)
    uint8_t _pinPWM2;
    uint8_t _pinDir2;
    uint8_t _pinEn2;

    // Estado interno
    short _currentSpeed;
    
    // Constantes de dirección internas (Monster Shield logic)
    static const uint8_t BRAKE = 0;
    static const uint8_t CW    = 1;
    static const uint8_t CCW   = 2;

    void _setMotor(uint8_t motor, uint8_t direct, uint8_t pwm);

public:
    MotorController(
        uint8_t pinLeftPWM, uint8_t pinLeftDir, uint8_t pinLeftEn,
        uint8_t pinRightPWM, uint8_t pinRightDir, uint8_t pinRightEn
    );

    void begin();
    void stop();
    void forward(uint8_t speed);
    void reverse(uint8_t speed);
    void turnLeft(uint8_t speed);
    void turnRight(uint8_t speed);
    
    // Control granular
    void drive(int16_t leftSpeed, int16_t rightSpeed);
};

#endif
