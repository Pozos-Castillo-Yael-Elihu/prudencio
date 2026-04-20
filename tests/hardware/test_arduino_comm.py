import pytest

class DummySerial:
    def __init__(self):
        self.written = []
        self.to_read = ["ACK:MOTOR:120\n", "ERROR:Invalid\n", "PONG\n"]

    def write(self, data):
        self.written.append(data.decode() if isinstance(data, bytes) else data)

    def readline(self):
        if self.to_read:
            return self.to_read.pop(0).encode()
        return b""

    def close(self):
        pass

def test_send_motor_command(monkeypatch):
    # Simula el objeto serial.Serial en robot_controller
    import backend.robot_controller as rc
    monkeypatch.setattr(rc, "serial", DummySerial)
    controller = rc.RobotController()
    controller.serial = DummySerial()
    # Simula enviar comando y recibir ACK
    controller.serial.to_read = ["ACK:MOTOR:120\n"]
    result = controller.send_command("MOTOR:120")
    assert result == "ACK:MOTOR:120"

def test_ping(monkeypatch):
    import backend.robot_controller as rc
    monkeypatch.setattr(rc, "serial", DummySerial)
    controller = rc.RobotController()
    controller.serial = DummySerial()
    controller.serial.to_read = ["PONG\n"]
    result = controller.send_command("PING")
    assert result == "PONG"