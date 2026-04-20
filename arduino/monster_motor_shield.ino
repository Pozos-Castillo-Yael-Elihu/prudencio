#define BRAKE 0
#define CW    1
#define CCW   2

// MOTOR 1
#define MOTOR_A1_PIN 7
#define MOTOR_B1_PIN 8

// MOTOR 2
#define MOTOR_A2_PIN 4
#define MOTOR_B2_PIN 9

#define PWM_MOTOR_1 5
#define PWM_MOTOR_2 6

#define EN_PIN_1 A0
#define EN_PIN_2 A1

#define MOTOR_1 0
#define MOTOR_2 1

short usSpeed = 150;  // Default motor speed
unsigned short usMotor_Status = BRAKE;

void setup() {
  pinMode(MOTOR_A1_PIN, OUTPUT);
  pinMode(MOTOR_B1_PIN, OUTPUT);
  pinMode(MOTOR_A2_PIN, OUTPUT);
  pinMode(MOTOR_B2_PIN, OUTPUT);
  pinMode(PWM_MOTOR_1, OUTPUT);
  pinMode(PWM_MOTOR_2, OUTPUT);
  pinMode(EN_PIN_1, OUTPUT);
  pinMode(EN_PIN_2, OUTPUT);

  Serial.begin(9600);
  Serial.println("Begin motor control");
  Serial.println("1. STOP");
  Serial.println("2. FORWARD");
  Serial.println("3. REVERSE");
  Serial.println("+. INCREASE SPEED");
  Serial.println("-. DECREASE SPEED");
}

void loop() {
  if (Serial.available()) {
    char user_input = Serial.read();
    digitalWrite(EN_PIN_1, HIGH);
    digitalWrite(EN_PIN_2, HIGH);

    switch (user_input) {
      case '1': Stop(); break;
      case '2': Forward(); break;
      case '3': Reverse(); break;
      case '+': IncreaseSpeed(); break;
      case '-': DecreaseSpeed(); break;
      default: Serial.println("Invalid option entered."); break;
    }
  }
}

void Stop() {
  Serial.println("Stop");
  usMotor_Status = BRAKE;
  motorGo(MOTOR_1, usMotor_Status, 0);
  motorGo(MOTOR_2, usMotor_Status, 0);
}

void Forward() {
  Serial.println("Forward");
  usMotor_Status = CW;
  motorGo(MOTOR_1, usMotor_Status, usSpeed);
  motorGo(MOTOR_2, usMotor_Status, usSpeed);
}

void Reverse() {
  Serial.println("Reverse");
  usMotor_Status = CCW;
  motorGo(MOTOR_1, usMotor_Status, usSpeed);
  motorGo(MOTOR_2, usMotor_Status, usSpeed);
}

void IncreaseSpeed() {
  usSpeed = min(usSpeed + 10, 255);
  Serial.print("Speed +: "); Serial.println(usSpeed);
  motorGo(MOTOR_1, usMotor_Status, usSpeed);
  motorGo(MOTOR_2, usMotor_Status, usSpeed);
}

void DecreaseSpeed() {
  usSpeed = max(usSpeed - 10, 0);
  Serial.print("Speed -: "); Serial.println(usSpeed);
  motorGo(MOTOR_1, usMotor_Status, usSpeed);
  motorGo(MOTOR_2, usMotor_Status, usSpeed);
}

void motorGo(uint8_t motor, uint8_t direct, uint8_t pwm) {
  if (motor == MOTOR_1) {
    digitalWrite(MOTOR_A1_PIN, direct == CW ? LOW : (direct == CCW ? HIGH : LOW));
    digitalWrite(MOTOR_B1_PIN, direct == CW ? HIGH : (direct == CCW ? LOW : LOW));
    analogWrite(PWM_MOTOR_1, pwm);
  } else if (motor == MOTOR_2) {
    digitalWrite(MOTOR_A2_PIN, direct == CW ? LOW : (direct == CCW ? HIGH : LOW));
    digitalWrite(MOTOR_B2_PIN, direct == CW ? HIGH : (direct == CCW ? LOW : LOW));
    analogWrite(PWM_MOTOR_2, pwm);
  }
}