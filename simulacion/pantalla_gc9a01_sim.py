class PantallaGC9A01Sim:
    def __init__(self):
        self.content = ""

    def display_text(self, text):
        self.content = text
        print(f"[PantallaGC9A01Sim] Display: {text}")

    def clear(self):
        self.content = ""
        print("[PantallaGC9A01Sim] Screen cleared")