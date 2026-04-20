import pytest

class DummySerial:
    def __init__(self):
        self.written = []
        self.to_read = ["LINE:512,DIST:123\n"]

    def write(self, data):
        self.written.append(data.decode() if isinstance(data, bytes) else data)

    def readline(self):
        if self.to_read:
            return self.to_read.pop(0).encode()
        return b""

    def close(self):
        pass

def test_sensor_readings(monkeypatch):
    import backend.robot_controller as rc
    monkeypatch.setattr(rc, "serial", DummySerial)
    controller = rc.RobotController()
    controller.serial = DummySerial()
    controller.serial.to_read = ["LINE:512,DIST:123\n"]
    result = controller.send_command("READ_SENSORS")
    assert "LINE:512" in result and "DIST:123" in result