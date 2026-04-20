/*
 * PRUDENCIO ROBOT - CONFIGURACIÓN HARDWARE DE ARDUINO
 * ====================================================
 * 
 * Este archivo contiene todas las configuraciones hardware del robot Prudencio,
 * incluyendo asignación de pines, constantes de operación y parámetros
 * de calibración para todos los componentes del sistema.
 * 
 * RESPONSABILIDADES:
 * ------------------
 * - Definición de mapeo de pines GPIO
 * - Constantes de configuración hardware
 * - Parámetros de calibración de sensores
 * - Configuraciones de protocolo de comunicación
 * - Límites de seguridad y operación
 * 
 * ORGANIZACIÓN:
 * -------------
 * 1. Configuración de motores y actuadores
 * 2. Configuración de servomotores
 * 3. Configuración de sensores
 * 4. Parámetros de comunicación
 * 5. Constantes de seguridad y límites
 * 
 * COMPATIBILIDAD:
 * ---------------
 * - Arduino Uno (ATmega328P)
 * - Arduino Nano (ATmega328P)
 * - Compatible con Monster Motor Shield
 * - Extensible para Arduino Mega
 * 
 * AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
 * VERSIÓN: 3.0
 * FECHA: Agosto 2025
 * LICENCIA: MIT
 */

#ifndef CONFIG_H
#define CONFIG_H

// =============================================================================
// CONFIGURACIÓN DE MOTORES Y SISTEMA DE LOCOMOCIÓN
// =============================================================================

// Pines de control de motores DC (Monster Motor Shield)
#define MOTOR_LEFT_PIN 3          // Motor izquierdo (PWM)
#define MOTOR_RIGHT_PIN 5         // Motor derecho (PWM)
#define MOTOR_LEFT_DIR_PIN 12     // Dirección motor izquierdo
#define MOTOR_RIGHT_DIR_PIN 13    // Dirección motor derecho

// Pines de habilitación de motores
#define MOTOR_LEFT_ENABLE_PIN 8   // Enable motor izquierdo
#define MOTOR_RIGHT_ENABLE_PIN 11 // Enable motor derecho

// Velocidades de operación (PWM 0-255)
#define MOTOR_SPEED_MIN 50        // Velocidad mínima para movimiento
#define MOTOR_SPEED_DEFAULT 180   // Velocidad por defecto
#define MOTOR_SPEED_MAX 255       // Velocidad máxima
#define MOTOR_TURN_SPEED 120      // Velocidad para giros

// =============================================================================
// CONFIGURACIÓN DE SERVOMOTORES
// =============================================================================

// Pines de control de servomotores
#define SERVO_CAMERA_PAN_PIN 9    // Servo horizontal de cámara
#define SERVO_CAMERA_TILT_PIN 10  // Servo vertical de cámara
#define SERVO_ARM_BASE_PIN 6      // Servo base del brazo
#define SERVO_ARM_SHOULDER_PIN 7  // Servo hombro del brazo

// Ángulos de operación (0-180 grados)
#define SERVO_ANGLE_MIN 0         // Ángulo mínimo
#define SERVO_ANGLE_MAX 180       // Ángulo máximo
#define SERVO_ANGLE_CENTER 90     // Posición central
#define SERVO_SPEED_DELAY 15      // Delay entre pasos (ms)

// Posiciones predefinidas para cámara
#define CAMERA_PAN_CENTER 90      // Cámara centrada horizontalmente
#define CAMERA_TILT_HORIZON 90    // Cámara en horizonte
#define CAMERA_TILT_DOWN 45       // Cámara hacia abajo
#define CAMERA_TILT_UP 135        // Cámara hacia arriba

// =============================================================================
// CONFIGURACIÓN DE SENSORES
// =============================================================================

// Pines de sensores ultrasónicos (HC-SR04)
#define ULTRASONIC_FRONT_TRIG 2   // Trigger sensor frontal
#define ULTRASONIC_FRONT_ECHO 4   // Echo sensor frontal
#define ULTRASONIC_REAR_TRIG A2   // Trigger sensor trasero
#define ULTRASONIC_REAR_ECHO A3   // Echo sensor trasero

// Pines de sensores de línea
#define SENSOR_LINE_LEFT_PIN A0   // Sensor línea izquierdo
#define SENSOR_LINE_CENTER_PIN A1 // Sensor línea central
#define SENSOR_LINE_RIGHT_PIN A4  // Sensor línea derecho

// Pines de sensores ambientales
#define SENSOR_TEMPERATURE_PIN A5 // Sensor de temperatura
#define SENSOR_LIGHT_PIN A6       // Sensor de luminosidad
#define SENSOR_BATTERY_PIN A7     // Monitor de voltaje batería

// Calibración de sensores ultrasónicos
#define ULTRASONIC_MAX_DISTANCE 400  // Distancia máxima en cm
#define ULTRASONIC_MIN_DISTANCE 2    // Distancia mínima en cm
#define ULTRASONIC_TIMEOUT 30000     // Timeout en microsegundos

// Umbrales de sensores de línea (valores ADC)
#define LINE_THRESHOLD_BLACK 300     // Umbral para detectar línea negra
#define LINE_THRESHOLD_WHITE 700     // Umbral para detectar superficie blanca

// =============================================================================
// CONFIGURACIÓN DE COMUNICACIÓN
// =============================================================================

// Parámetros de comunicación serie
#define SERIAL_BAUDRATE 9600         // Velocidad de comunicación
#define SERIAL_TIMEOUT 1000          // Timeout de lectura en ms
#define COMMAND_BUFFER_SIZE 64       // Tamaño del buffer de comandos
#define RESPONSE_BUFFER_SIZE 128     // Tamaño del buffer de respuestas

// Caracteres especiales del protocolo
#define COMMAND_TERMINATOR '\n'      // Terminador de comandos
#define FIELD_SEPARATOR ':'          // Separador de campos
#define DATA_SEPARATOR ','           // Separador de datos

// =============================================================================
// CONSTANTES DE SEGURIDAD Y LÍMITES
// =============================================================================

// Timeouts de seguridad
#define COMMAND_TIMEOUT 2000         // Timeout de comandos en ms
#define MOTOR_STOP_TIMEOUT 5000      // Stop automático en ms
#define SENSOR_READ_INTERVAL 100     // Intervalo de lectura sensores

// Límites de seguridad
#define MIN_OBSTACLE_DISTANCE 10     // Distancia mínima de obstáculo (cm)
#define MAX_MOTOR_CURRENT 2000       // Corriente máxima motores (mA)
#define MIN_BATTERY_VOLTAGE 6.0      // Voltaje mínimo batería (V)
#define MAX_TEMPERATURE 70           // Temperatura máxima (°C)

// Configuraciones de debugging
#define DEBUG_ENABLED 1              // Habilitar mensajes debug
#define LED_STATUS_PIN 13            // LED indicador de estado
#define BUZZER_PIN A8                // Pin del buzzer de alertas

// =============================================================================
// MACROS AUXILIARES
// =============================================================================

// Macro para convertir ángulos a pulsos PWM para servos
#define ANGLE_TO_PULSE(angle) (map(angle, 0, 180, 544, 2400))

// Macro para validar rangos de ángulos
#define VALID_ANGLE(angle) (angle >= SERVO_ANGLE_MIN && angle <= SERVO_ANGLE_MAX)

// Macro para validar velocidades de motor
#define VALID_SPEED(speed) (speed >= MOTOR_SPEED_MIN && speed <= MOTOR_SPEED_MAX)

// Macros para control de debugging
#if DEBUG_ENABLED
  #define DEBUG_PRINT(x) Serial.print(x)
  #define DEBUG_PRINTLN(x) Serial.println(x)
#else
  #define DEBUG_PRINT(x)
  #define DEBUG_PRINTLN(x)
#endif

#endif // CONFIG_H