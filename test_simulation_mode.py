#!/usr/bin/env python3
"""
Script de prueba para verificar que el modo de simulación funciona correctamente.
"""

import os
import sys
import time
import requests

def test_simulation_mode():
    """Prueba que el modo de simulación se establece correctamente."""
    
    print("🧪 Probando establecimiento del modo de simulación...")
    
    # Establecer la variable de entorno
    os.environ["PRUDENCIO_SIM"] = "true"
    print(f"✅ Variable PRUDENCIO_SIM establecida: {os.environ.get('PRUDENCIO_SIM')}")
    
    # Probar la función de detección del módulo IA
    try:
        sys.path.insert(0, "/home/yoyyo/Escritorio/Prudencio")
        
        # Solo importar las funciones de detección, no el módulo completo
        import backend.ia_module as ia_module
        
        mode = ia_module._get_simulation_mode()
        print(f"✅ Modo detectado por _get_simulation_mode(): {mode}")
        
        components = ia_module._load_simulation_components()
        print(f"✅ Componentes de simulación cargados: {components is not None}")
        
        if mode and components:
            print("🎉 ¡Modo de simulación funcionando correctamente!")
            return True
        else:
            print("❌ Modo de simulación no funciona")
            return False
            
    except Exception as e:
        print(f"❌ Error probando módulo IA: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_backend_status():
    """Prueba los endpoints del backend (v2) en modo simulación."""
    base = "http://localhost:8000/api/v2"
    try:
        print("\n🌐 Probando endpoint health (v2)...")
        h = requests.get(f"{base}/health", timeout=2)
        print(f"Health: {h.status_code} -> {h.json() if h.ok else h.text}")
    except Exception as e:
        print(f"⚠️ No se pudo conectar a /health: {e}")

    try:
        print("\n🌐 Probando endpoint de status del sistema (v2)...")
        resp = requests.get(f"{base}/status", timeout=2)
        if resp.ok:
            data = resp.json()
            sim_mode = data.get("ia", {}).get("simulation_mode", False)
            print(f"✅ Estado del backend - Simulación: {sim_mode}")
        else:
            print(f"⚠️ /status respondió {resp.status_code}: {resp.text}")
            sim_mode = None
    except Exception as e:
        print(f"⚠️ No se pudo conectar a /status: {e}")
        sim_mode = None

    # Intentar obtener un frame JPEG
    try:
        print("\n🖼️ Probando endpoint de frame (v2)...")
        f = requests.get(f"{base}/ia/frame", timeout=3)
        ct = f.headers.get("content-type", "")
        ok = f.ok and ct.startswith("image/") and len(f.content) > 1000
        print(f"Frame OK: {ok} (ct={ct}, len={len(f.content) if f.ok else 0})")
    except Exception as e:
        print(f"⚠️ No se pudo obtener frame: {e}")

    return sim_mode

if __name__ == "__main__":
    print("🤖 PRUDENCIO - Prueba de Modo de Simulación")
    print("=" * 50)
    
    # Prueba 1: Modo de simulación en el módulo IA
    ia_test = test_simulation_mode()
    
    # Prueba 2: Estado del backend (si está ejecutándose)
    backend_test = test_backend_status()
    
    print("\n📊 RESULTADOS:")
    print(f"Módulo IA: {'✅ OK' if ia_test else '❌ FALLO'}")
    if backend_test is not None:
        print(f"Backend: {'✅ OK' if backend_test else '❌ FALLO'}")
    else:
        print("Backend: ⚠️ NO DISPONIBLE")
    
    if ia_test:
        print("\n🎉 El modo de simulación debería funcionar correctamente!")
    else:
        print("\n❌ Hay problemas con el modo de simulación")
