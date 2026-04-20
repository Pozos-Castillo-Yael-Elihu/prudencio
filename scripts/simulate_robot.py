#!/usr/bin/env python3
import time

class SimulatedRobot:
    def __init__(self):
        self.position = 0
        self.running = True

    def move_forward(self, steps=1):
        self.position += steps
        print(f"Robot avanzó a la posición {self.position}")

    def stop(self):
        self.running = False
        print("Robot detenido.")

def main():
    robot = SimulatedRobot()
    print("Simulación iniciada. Ctrl+C para detener.")
    try:
        while robot.running:
            robot.move_forward()
            time.sleep(1)
    except KeyboardInterrupt:
        robot.stop()

if __name__ == "__main__":
    main()