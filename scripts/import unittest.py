import unittest
from backend.ws_handler import WebSocketHandler

class TestWebSocketHandler(unittest.TestCase):
    def test_initialization(self):
        ws_handler = WebSocketHandler()
        self.assertEqual(len(ws_handler.clients), 0)

if __name__ == "__main__":
    unittest.main()