/*
 * PRUDENCIO ROBOT - FIRMWARE V3.1 (MODULAR)
 * =========================================
 * Integración con librerías C++ nativas para mejor mantenibilidad.
 */

#include "config.h"
#include "src/MotorController.h"
#include "src/SensorManager.h"
#include "servo_control.ino"   // Mantenemos legacy por ahora (migración parcial)
#include "communication.ino"   // Mantenemos legacy por ahora
#include "utils.ino"

// =============================================================================
// INSTANCIAS GLOBALES (Inyección de Dependencias)
// =============================================================================

// Monster Motor Shield: PWM L/R, DIR L/R, EN L/R
// Pines según config.h:
// PWM: 3, 5
// DIR: 12, 13 (Asumiendo 1 pin DIR por motor como se definió en MotorController.cpp)
// EN: 8, 11
MotorController motors(
    MOTOR_LEFT_PIN, MOTOR_LEFT_DIR_PIN, MOTOR_LEFT_ENABLE_PIN,    // Izquierdo
    MOTOR_RIGHT_PIN, MOTOR_RIGHT_DIR_PIN, MOTOR_RIGHT_ENABLE_PIN  // Derecho
);

SensorManager sensors(
    ULTRASONIC_FRONT_TRIG, ULTRASONIC_FRONT_ECHO,
    SENSOR_LINE_LEFT_PIN, SENSOR_LINE_CENTER_PIN, SENSOR_LINE_RIGHT_PIN
);

// Variables de estado
unsigned long lastSensorRead = 0;
const unsigned long sensorInterval = 100;
unsigned long lastCommandTime = 0;
const unsigned long commandTimeout = 2000;
bool emergencyStop = false;

void setup() {
    Serial.begin(9600);
    delay(1000);

    // Inicializar subsistemas modulares
    motors.begin();
    sensors.begin();
    sensors.setEnvironmentPins(SENSOR_BATTERY_PIN, SENSOR_LIGHT_PIN, SENSOR_TEMPERATURE_PIN);

    // Inicializar subsistemas legacy
    setupServos();
    setupCommunication(); 

    lastCommandTime = millis();
    debugMessage("Prudencio Firmware V3.1 Ready (Modular)");
    Serial.println("{\"status\":\"ready\",\"version\":\"3.1.0\",\"mode\":\"modular\"}");
}

void loop() {
    // 1. COMUNICACIÓN (Legacy wrapper que llama a nuestras nuevas clases)
    handleCommunication(); 

    // 2. SENSORES
    if (millis() - lastSensorRead >= sensorInterval) {
        SensorData data = sensors.readAll();
        // Enviar formato compatible con backend actual
        Serial.print("DIST:"); Serial.print(data.distanceCm);
        Serial.print(",LINE:"); Serial.print(data.lineCenter); // Simplificado por compatibilidad
        Serial.print(",BAT:"); Serial.println(data.batteryVoltage);
        lastSensorRead = millis();
    }

    // 3. SEGURIDAD
    if (millis() - lastCommandTime > commandTimeout) {
        if (!emergencyStop) {
            motors.stop();
            emergencyStop = true;
            debugMessage("Timeout Safety Stop");
        }
    } else {
        emergencyStop = false;
    }

    // 4. CONTROL MOTOR (Se delega a handleCommunication que llamará a motors.drive)
    // Nota: handleCommunication necesita ser actualizado para usar 'motors' en vez de funciones globales
}

// =============================================================================
// ADAPTADORES PARA CÓDIGO LEGACY (Mantiene compatibilidad con communication.ino)
// =============================================================================

// Estas funciones reemplazan a las definidas en motor_control.ino antiguo
// communication.ino llama a estas funciones, y nosotros las redirigimos a la clase.

void stopAllMotors() {
    motors.stop();
}

void moveForward(int speed) {
    motors.forward(speed);
    lastCommandTime = millis();
}

void moveBackward(int speed) {
    motors.reverse(speed);
    lastCommandTime = millis();
}

void turnLeft(int speed) {
    motors.turnLeft(speed);
    lastCommandTime = millis();
}

void turnRight(int speed) {
    motors.turnRight(speed);
    lastCommandTime = millis();
}

// Si communication.ino usa 'controlMotors()' en el loop, lo definimos vacío
// porque nuestra clase maneja el estado internamente si se llama a drive()
void controlMotors() {
    // No-op en arquitectura POO directa, el estado se setea en los comandos
}