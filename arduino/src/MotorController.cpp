/**
 * @file MotorController.cpp
 * @brief Implementación de la clase controladora de motores DC.
 * @author YoyobubuXD
 * @date 2024
 * 
 * Este módulo gestiona la lógica de bajo nivel para los puentes H (H-Bridges).
 * Abstrae las señales PWM y de Dirección para ofrecer una interfaz simple:
 * Adelante, Atrás, Girar y Parar.
 */

#include "MotorController.h"

/**
 * @brief Constructor del controlador.
 * 
 * Inicializa los pines pero NO configura los modos (input/output) aun.
 * Se debe llamar a `begin()` en el `setup()` de Arduino.
 * 
 * @param pinLeftPWM Pin PWM para velocidad motor izquierdo.
 * @param pinLeftDir Pin Digital para dirección motor izquierdo.
 * @param pinLeftEn Pin Digital para habilitar motor izquierdo (Enable).
 * ...
 */
MotorController::MotorController(
    uint8_t pinLeftPWM, uint8_t pinLeftDir, uint8_t pinLeftEn,
    uint8_t pinRightPWM, uint8_t pinRightDir, uint8_t pinRightEn
) {
    _pinPWM1 = pinLeftPWM;
    _pinDir1 = pinLeftDir;
    _pinEn1  = pinLeftEn;
    
    _pinPWM2 = pinRightPWM;
    _pinDir2 = pinRightDir;
    _pinEn2  = pinRightEn;
    
    _currentSpeed = 0;
}

void MotorController::begin() {
    pinMode(_pinPWM1, OUTPUT);
    pinMode(_pinDir1, OUTPUT);
    pinMode(_pinEn1,  OUTPUT);
    
    pinMode(_pinPWM2, OUTPUT);
    pinMode(_pinDir2, OUTPUT);
    pinMode(_pinEn2,  OUTPUT);
    
    stop();
}

/**
 * @brief Controla el puente H de un motor específico.
 * 
 * @note Esta función asume una lógica estándar DIR/PWM.
 * Si se utiliza un hardware diverso (como L298N o Monster Moto original
 * con lógica doble INA/INB), se debe adaptar esta sección.
 * 
 * @todo Agregar soporte mediante #ifdef para diferentes tipos de Drivers (L298N, TB6612).
 * 
 * @param motor ID del motor (1: Izquierdo, 2: Derecho).
 * @param direct Dirección (CW: Clockwise, CCW: Counter-Clockwise).
 * @param pwm Ciclo de trabajo (0-255).
 */
void MotorController::_setMotor(uint8_t motor, uint8_t direct, uint8_t pwm) {
    if (motor == 1) { // Lógica Motor Izquierdo
        // NOTA: Configuración de hardware para Monster Shield / Generic Driver
        digitalWrite(_pinDir1, direct == CW ? HIGH : LOW); 
        analogWrite(_pinPWM1, pwm);
        digitalWrite(_pinEn1, HIGH); // Habilitar puente
    } else { // Lógica Motor Derecho
        digitalWrite(_pinDir2, direct == CW ? HIGH : LOW);
        analogWrite(_pinPWM2, pwm);
        digitalWrite(_pinEn2, HIGH); // Habilitar puente
    }
}

// Sobreescribiendo con lógica robusta basada en config.h "MOTOR_LEFT_DIR_PIN"
// Si el hardware usa 1 pin DIR, entonces:
void MotorController::stop() {
    _currentSpeed = 0;
    analogWrite(_pinPWM1, 0);
    analogWrite(_pinPWM2, 0);
    digitalWrite(_pinEn1, LOW);
    digitalWrite(_pinEn2, LOW);
}

void MotorController::forward(uint8_t speed) {
    _currentSpeed = speed;
    _setMotor(1, CW, speed);
    _setMotor(2, CW, speed);
}

void MotorController::reverse(uint8_t speed) {
    _currentSpeed = speed;
    _setMotor(1, CCW, speed);
    _setMotor(2, CCW, speed);
}

void MotorController::turnLeft(uint8_t speed) {
    _setMotor(1, CCW, speed);
    _setMotor(2, CW, speed);
}

void MotorController::turnRight(uint8_t speed) {
    _setMotor(1, CW, speed);
    _setMotor(2, CCW, speed);
}

void MotorController::drive(int16_t leftSpeed, int16_t rightSpeed) {
    // Control diferencial directo
    uint8_t dir1 = leftSpeed >= 0 ? CW : CCW;
    uint8_t dir2 = rightSpeed >= 0 ? CW : CCW;
    
    _setMotor(1, dir1, abs(leftSpeed));
    _setMotor(2, dir2, abs(rightSpeed));
}
