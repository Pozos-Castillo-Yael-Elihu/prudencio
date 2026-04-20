import asyncio
import serial
from concurrent.futures import ThreadPoolExecutor

class ArduinoSerial:
    def __init__(self, port, baudrate):
        self.serial = serial.Serial(port, baudrate, timeout=1)
        self.executor = ThreadPoolExecutor(max_workers=1)

    async def send_async(self, command):
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(self.executor, self.serial.write, command.encode())

    async def read_async(self):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.executor, self.serial.readline)