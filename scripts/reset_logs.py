#!/usr/bin/env python3
import os

LOGS_DIR = os.path.join(os.path.dirname(__file__), '..', 'logs')

def reset_logs():
    if not os.path.exists(LOGS_DIR):
        print(f"No existe la carpeta de logs: {LOGS_DIR}")
        return
    for fname in os.listdir(LOGS_DIR):
        fpath = os.path.join(LOGS_DIR, fname)
        if os.path.isfile(fpath):
            open(fpath, 'w').close()
            print(f"Limpiado: {fpath}")
    print("Todos los logs han sido limpiados.")

if __name__ == "__main__":
    reset_logs()