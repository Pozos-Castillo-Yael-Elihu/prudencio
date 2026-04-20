import importlib
import os
import sys
import platform
import logging

try:
    import serial
except ImportError:
    serial = None

try:
    import cv2
except ImportError:
    cv2 = None

try:
    import pyaudio
except ImportError:
    pyaudio = None

try:
    import speech_recognition
except ImportError:
    speech_recognition = None

try:
    import torch
except ImportError:
    torch = None

try:
    import face_recognition
except ImportError:
    face_recognition = None

try:
    import deepface
except ImportError:
    deepface = None

try:
    import RPi.GPIO
except ImportError:
    RPi = None

COMPONENTS = {
    "serial_port": {
        "desc": "Puerto serie Arduino",
        "required": True,
        "test": lambda: _test_serial_port(),
    },
    "camera": {
        "desc": "Cámara (OpenCV)",
        "required": True,
        "test": lambda: _test_camera(),
    },
    "audio_input": {
        "desc": "Micrófono (PyAudio)",
        "required": False,
        "test": lambda: _test_audio_input(),
    },
    "speech_recognition": {
        "desc": "Reconocimiento de voz (SpeechRecognition/Vosk)",
        "required": False,
        "test": lambda: _test_speech_recognition(),
    },
    "gpu": {
        "desc": "GPU disponible (PyTorch)",
        "required": False,
        "test": lambda: _test_gpu(),
    },
    "face_recognition": {
        "desc": "Reconocimiento facial (face_recognition)",
        "required": False,
        "test": lambda: _test_face_recognition(),
    },
    "deepface": {
        "desc": "DeepFace (emociones, edad, género)",
        "required": False,
        "test": lambda: _test_deepface(),
    },
    "gpio": {
        "desc": "GPIO (Raspberry Pi)",
        "required": False,
        "test": lambda: _test_gpio(),
    },
    "config_file": {
        "desc": "Archivo de configuración",
        "required": True,
        "test": lambda: _test_config_file(),
    },
    "frontend_dir": {
        "desc": "Directorio frontend",
        "required": True,
        "test": lambda: _test_frontend_dir(),
    },
    "logs_dir": {
        "desc": "Directorio de logs",
        "required": True,
        "test": lambda: _test_logs_dir(),
    },
}

def _test_serial_port():
    from backend.config import get_config
    port = get_config().get("serial_port", "/dev/ttyUSB0")
    if serial is None:
        return False, "pyserial no instalado"
    try:
        s = serial.Serial(port, 9600, timeout=1)
        s.close()
        return True, f"Puerto {port} OK"
    except Exception as e:
        return False, f"No se pudo abrir {port}: {e}"

def _test_camera():
    if cv2 is None:
        return False, "opencv-python no instalado"
    try:
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return False, "No se detectó cámara"
        ret, frame = cap.read()
        cap.release()
        if not ret or frame is None:
            return False, "No se pudo capturar imagen"
        return True, "Cámara OK"
    except Exception as e:
        return False, f"Error cámara: {e}"

def _test_audio_input():
    if pyaudio is None:
        return False, "pyaudio no instalado"
    try:
        pa = pyaudio.PyAudio()
        count = pa.get_device_count()
        pa.terminate()
        if count == 0:
            return False, "No se detectó micrófono"
        return True, "Micrófono OK"
    except Exception as e:
        return False, f"Error micrófono: {e}"

def _test_speech_recognition():
    if speech_recognition is None:
        return False, "speech_recognition no instalado"
    try:
        import vosk
        return True, "SpeechRecognition y Vosk OK"
    except ImportError:
        return True, "SpeechRecognition OK, Vosk no instalado"
    except Exception as e:
        return False, f"Error SpeechRecognition: {e}"

def _test_gpu():
    if torch is None:
        return False, "torch no instalado"
    try:
        if torch.cuda.is_available():
            return True, f"GPU detectada: {torch.cuda.get_device_name(0)}"
        else:
            return False, "No se detectó GPU CUDA"
    except Exception as e:
        return False, f"Error GPU: {e}"

def _test_face_recognition():
    if face_recognition is None:
        return False, "face_recognition no instalado"
    try:
        # Simple import test
        return True, "face_recognition OK"
    except Exception as e:
        return False, f"Error face_recognition: {e}"

def _test_deepface():
    if deepface is None:
        return False, "deepface no instalado"
    try:
        # Simple import test
        return True, "deepface OK"
    except Exception as e:
        return False, f"Error deepface: {e}"

def _test_gpio():
    if RPi is None:
        return False, "RPi.GPIO no instalado"
    try:
        # Simple import test
        return True, "RPi.GPIO OK"
    except Exception as e:
        return False, f"Error GPIO: {e}"

def _test_config_file():
    config_path = os.path.join(os.path.dirname(__file__), "../../config/config.json")
    if os.path.exists(config_path):
        return True, f"Config OK: {config_path}"
    else:
        return False, f"Falta archivo de configuración: {config_path}"

def _test_frontend_dir():
    frontend_path = os.path.join(os.path.dirname(__file__), "../../frontend")
    if os.path.isdir(frontend_path):
        return True, f"Frontend OK: {frontend_path}"
    else:
        return False, f"Falta directorio frontend: {frontend_path}"

def _test_logs_dir():
    logs_path = os.path.join(os.path.dirname(__file__), "../../logs")
    if os.path.isdir(logs_path):
        return True, f"Logs OK: {logs_path}"
    else:
        return False, f"Falta directorio logs: {logs_path}"

def run_autodiagnostico(verbose=True):
    """
    Ejecuta el autodiagnóstico de todos los componentes.
    Devuelve un diccionario con el estado de cada componente.
    """
    results = {}
    for key, comp in COMPONENTS.items():
        try:
            ok, msg = comp["test"]()
        except Exception as e:
            ok, msg = False, f"Error inesperado: {e}"
        results[key] = {
            "desc": comp["desc"],
            "required": comp["required"],
            "ok": ok,
            "msg": msg,
        }
        if verbose:
            status = "✅" if ok else ("⚠️" if not comp["required"] else "❌")
            print(f"{status} {comp['desc']}: {msg}")
    return results

if __name__ == "__main__":
    print("=== AUTODIAGNÓSTICO PRUDENCIO ===")
    print(f"Python: {platform.python_version()} | OS: {platform.system()} {platform.release()}")
    res = run_autodiagnostico()
    errors = [k for k, v in res.items() if v["required"] and not v["ok"]]
    if errors:
        print("\nComponentes críticos faltantes o con error:")
        for k in errors:
            print(f" - {COMPONENTS[k]['desc']}: {res[k]['msg']}")
        sys.exit(2)
    else:
        print("\nTodos los componentes críticos están OK.")