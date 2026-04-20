import time
from src.comunicacion.usb_serial import ArduinoSerial

def calibrate_sensors():
    arduino = ArduinoSerial(port="/dev/ttyUSB0", baudrate=9600)
    print("Iniciando calibración de sensores...")

    # Enviar comando de calibración al Arduino
    arduino.send_async("CALIBRATE")
    time.sleep(2)

    # Leer respuesta del Arduino
    response = arduino.read_async()
    if response.strip() == "CALIBRATION_DONE":
        print("Calibración completada exitosamente.")
    else:
        print("Error durante la calibración.")

if __name__ == "__main__":
    calibrate_sensors()