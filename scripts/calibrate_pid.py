#!/usr/bin/env python3
# filepath: scripts/calibrate_pid.py

import argparse
import os
import sys

# Permite importar src aunque se ejecute desde scripts/
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.control.pid_controller import PIDController

def calibrate_pid(kp, ki, kd, start, stop, step, output_file=None):
    """
    Realiza una simulación de calibración del controlador PID.
    """
    pid = PIDController(kp=kp, ki=ki, kd=kd)
    print(f"Iniciando calibración del controlador PID (kp={kp}, ki={ki}, kd={kd})...")

    results = []
    for setpoint in range(start, stop + 1, step):
        current_value = setpoint * 0.8  # Simulación de un valor actual
        control_signal = pid.compute(setpoint, current_value)
        result = {
            "setpoint": setpoint,
            "current_value": current_value,
            "control_signal": control_signal
        }
        results.append(result)
        print(f"Setpoint: {setpoint}, Valor actual: {current_value}, Señal de control: {control_signal}")

    if output_file:
        import json
        with open(output_file, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nResultados guardados en {output_file}")

def main():
    parser = argparse.ArgumentParser(description="Calibrar el controlador PID de Prudencio.")
    parser.add_argument("--kp", type=float, default=1.0, help="Valor de kp")
    parser.add_argument("--ki", type=float, default=0.1, help="Valor de ki")
    parser.add_argument("--kd", type=float, default=0.05, help="Valor de kd")
    parser.add_argument("--start", type=int, default=0, help="Setpoint inicial")
    parser.add_argument("--stop", type=int, default=100, help="Setpoint final")
    parser.add_argument("--step", type=int, default=10, help="Incremento de setpoint")
    parser.add_argument("--output", type=str, help="Archivo para guardar resultados (JSON)")
    args = parser.parse_args()

    calibrate_pid(args.kp, args.ki, args.kd, args.start, args.stop, args.step, args.output)

if __name__ == "__main__":
    main()