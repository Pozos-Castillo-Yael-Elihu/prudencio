#!/usr/bin/env python3
"""
PRUDENCIO ROBOT - DEPENDENCY VERIFICATION SYSTEM
==================================================

Este módulo implementa un sistema completo de verificación de dependencias
para el proyecto Prudencio, asegurando que todas las librerías críticas
estén correctamente instaladas y funcionales antes de la ejecución.

PROPÓSITO:
----------
- Verificar la disponibilidad de todas las dependencias críticas
- Categorizar las dependencias por funcionalidad (GUI, IA, Web, etc.)
- Proporcionar diagnósticos detallados del estado del sistema
- Ofrecer recomendaciones específicas de instalación
- Validar la compatibilidad del entorno Python

FUNCIONAMIENTO:
---------------
1. Importa dinámicamente cada dependencia usando importlib
2. Clasifica las dependencias en categorías funcionales
3. Genera reportes de estado por categoría y general
4. Proporciona recomendaciones de instalación específicas
5. Retorna código de salida para integración con scripts de CI/CD

CONEXIONES:
-----------
- requirements/requirements.txt: Dependencias completas
- requirements/requirements_optimized.txt: Dependencias mínimas
- requirements/requirements_production.txt: Dependencias de producción
- install/setup_*.sh: Scripts de instalación automatizada
- backend/main.py: Punto de entrada principal del sistema

CATEGORÍAS DE DEPENDENCIAS:
---------------------------
- CRÍTICAS: Core del sistema (FastAPI, NumPy, etc.)
- GUI_3D: Interfaz gráfica y visualización 3D
- VISION: Visión por computadora y procesamiento de imágenes
- WEB: Framework web y comunicación HTTP
- CONTROL: Control de hardware y dispositivos
- IA: Inteligencia artificial y machine learning
- AUDIO: Procesamiento de audio y text-to-speech
- COMUNICACION: WebSockets y protocolos de red
- SISTEMA: Utilidades del sistema operativo

EJEMPLO DE USO:
---------------
```bash
# Verificación básica
python check_dependencies.py

# Verificación con código de salida para CI/CD
python check_dependencies.py && echo "Dependencies OK" || echo "Dependencies FAILED"
```

CÓDIGOS DE RETORNO:
-------------------
- 0: Todas las dependencias críticas están disponibles (≥75% success rate)
- 1: Dependencias críticas faltantes (<75% success rate)

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 2.0
FECHA: Agosto 2025
LICENCIA: MIT
"""

# ============================================================================
# IMPORTACIONES DEL SISTEMA
# ============================================================================
import sys          # Información del sistema Python y códigos de salida
import importlib    # Importación dinámica de módulos para verificación

# ============================================================================
# FUNCIÓN PRINCIPAL DE VERIFICACIÓN
# ============================================================================

def check_dependencies():
    """
    FUNCIÓN PRINCIPAL DE VERIFICACIÓN DE DEPENDENCIAS
    ==================================================
    
    Ejecuta una verificación completa de todas las dependencias críticas
    del proyecto Prudencio, proporcionando un análisis detallado del estado
    del sistema y recomendaciones específicas.
    
    ALGORITMO:
    ----------
    1. Muestra información del sistema Python
    2. Define lista de dependencias críticas con descripciones
    3. Categoriza dependencias por funcionalidad
    4. Importa cada dependencia dinámicamente
    5. Registra éxitos/fallos en diccionario de resultados
    6. Calcula porcentajes por categoría
    7. Genera reporte de estado general
    8. Proporciona recomendaciones de instalación
    
    ESTRUCTURA DE DATOS:
    --------------------
    - critical_deps: Lista de tuplas (módulo, descripción)
    - categories: Diccionario de categorías con listas de módulos
    - results: Diccionario de estado {módulo: bool}
    
    RETORNA:
    --------
    bool: True si ≥75% de dependencias están disponibles, False en caso contrario
    
    EFECTOS SECUNDARIOS:
    --------------------
    - Imprime reporte completo en stdout
    - Modifica el estado interno de results{}
    
    EXCEPCIONES MANEJADAS:
    ----------------------
    - ImportError: Módulo no encontrado (esperado)
    - Exception: Errores generales de importación (inesperados)
    """
    
    # ------------------------------------------------------------------------
    # CONFIGURACIÓN INICIAL Y BANNER DEL SISTEMA
    # ------------------------------------------------------------------------
    print("=" * 60)
    print("  VERIFICACIÓN DE DEPENDENCIAS - PROYECTO PRUDENCIO")
    print("=" * 60)
    print(f"Python version: {sys.version}")
    print()
    
    # ------------------------------------------------------------------------
    # DEFINICIÓN DE DEPENDENCIAS CRÍTICAS
    # ------------------------------------------------------------------------
    # Cada tupla contiene: (nombre_módulo, descripción_funcional)
    # Esta lista define todas las dependencias necesarias para el funcionamiento
    # completo del sistema Prudencio, organizadas por área funcional
    
    critical_deps = [
        # ====================================================================
        # GUI Y VISUALIZACIÓN - Interfaz gráfica y representación 3D
        # ====================================================================
        ('tkinter', 'GUI framework (incluido en Python estándar)'),
        ('matplotlib', 'Plotting y visualización 3D para simulación del robot'),
        ('matplotlib.backends.backend_tkagg', 'Backend tkinter para integración GUI'),
        ('mpl_toolkits.mplot3d', 'Renderizado 3D para visualización espacial'),
        
        # ====================================================================
        # PROCESAMIENTO DE DATOS - Computación numérica y análisis
        # ====================================================================
        ('numpy', 'Computación numérica y álgebra lineal'),
        ('PIL', 'Procesamiento de imágenes (Pillow) para manipulación visual'),
        ('cv2', 'OpenCV - Visión por computadora y análisis de video'),
        ('pandas', 'Análisis de datos y manipulación de datasets'),
        
        # ====================================================================
        # FRAMEWORK WEB - API REST y comunicación HTTP
        # ====================================================================
        ('fastapi', 'Framework web asíncrono para API REST'),
        ('pydantic', 'Validación de datos y serialización automática'),
        ('uvicorn', 'Servidor ASGI para aplicaciones asíncronas'),
        ('requests', 'Cliente HTTP síncrono para comunicación externa'),
        ('httpx', 'Cliente HTTP asíncrono para operaciones no bloqueantes'),
        
        # ====================================================================
        # AUDIO Y CONTROL - Dispositivos de entrada/salida
        # ====================================================================
        ('pygame', 'Control de joystick/Xbox y gestión de eventos'),
        ('pyttsx3', 'Text-to-Speech para síntesis de voz'),
        
        # ====================================================================
        # COMUNICACIÓN - Protocolos de red y conectividad
        # ====================================================================
        ('websockets', 'Comunicación WebSocket en tiempo real'),
        ('serial', 'Comunicación serie (pyserial) con Arduino'),
        
        # ====================================================================
        # INTELIGENCIA ARTIFICIAL - Machine Learning y reconocimiento
        # ====================================================================
        ('tensorflow', 'Framework de deep learning para modelos IA'),
        ('face_recognition', 'Reconocimiento facial basado en dlib'),
        ('sklearn', 'Scikit-learn para algoritmos de machine learning'),
        
        # ====================================================================
        # UTILIDADES DEL SISTEMA - Funciones básicas y monitoreo
        # ====================================================================
        ('psutil', 'Información del sistema y monitoreo de procesos'),
        ('asyncio', 'Programación asíncrona (incluido en Python 3.7+)'),
        ('threading', 'Soporte de hilos para concurrencia'),
        ('json', 'Procesamiento JSON (incluido en Python estándar)'),
        ('logging', 'Sistema de logs estructurado'),
        ('os', 'Interface del sistema operativo'),
        ('sys', 'Parámetros e información del intérprete Python'),
        ('time', 'Funciones de tiempo y temporización'),
        ('datetime', 'Manipulación de fechas y timestamps'),
        ('math', 'Operaciones matemáticas básicas'),
    ]
    
    # ------------------------------------------------------------------------
    # CATEGORIZACIÓN FUNCIONAL DE DEPENDENCIAS
    # ------------------------------------------------------------------------
    # Organiza las dependencias en categorías lógicas para análisis granular
    # y diagnóstico específico por área funcional del sistema
    
    categories = {
        # Dependencias absolutamente críticas para funcionamiento básico
        'CRÍTICAS': ['tkinter', 'numpy', 'matplotlib', 'fastapi', 'requests'],
        
        # Interfaz gráfica y visualización 3D del robot
        'GUI_3D': ['matplotlib.backends.backend_tkagg', 'mpl_toolkits.mplot3d', 'PIL'],
        
        # Visión por computadora y procesamiento de imágenes
        'VISION': ['cv2', 'numpy'],
        
        # Framework web y comunicación HTTP/REST
        'WEB': ['fastapi', 'pydantic', 'uvicorn', 'httpx'],
        
        # Control de hardware y dispositivos físicos
        'CONTROL': ['pygame', 'serial'],
        
        # Inteligencia artificial y machine learning
        'IA': ['tensorflow', 'face_recognition', 'sklearn'],
        
        # Procesamiento de audio y síntesis de voz
        'AUDIO': ['pyttsx3'],
        
        # Comunicación en tiempo real y protocolos de red
        'COMUNICACION': ['websockets'],
        
        # Utilidades del sistema operativo y monitoreo
        'SISTEMA': ['psutil', 'asyncio', 'json', 'os', 'sys', 'logging']
    }
    
    # ------------------------------------------------------------------------
    # INICIALIZACIÓN DE VARIABLES DE CONTROL
    # ------------------------------------------------------------------------
    results = {}           # Diccionario de resultados {módulo: bool}
    total_checked = 0      # Contador total de dependencias verificadas
    total_success = 0      # Contador de verificaciones exitosas
    
    # ------------------------------------------------------------------------
    # PROCESO DE VERIFICACIÓN DE DEPENDENCIAS
    # ------------------------------------------------------------------------
    print("VERIFICANDO DEPENDENCIAS:")
    print("-" * 60)
    
    # Itera sobre cada dependencia crítica realizando importación dinámica
    for module_name, description in critical_deps:
        total_checked += 1
        
        try:
            # Intenta importar el módulo dinámicamente
            importlib.import_module(module_name)
            status = "✅ DISPONIBLE"
            results[module_name] = True
            total_success += 1
            
        except ImportError as e:
            # Módulo no encontrado - Error esperado para dependencias faltantes
            status = f"❌ FALTANTE"
            results[module_name] = False
            
        except Exception as e:
            # Error inesperado durante la importación (conflictos, versiones, etc.)
            status = f"⚠️  ERROR: {str(e)[:30]}..."
            results[module_name] = False
            
        # Formatea la salida con ancho fijo para mejor legibilidad
        print(f"{module_name:<35} {status}")
    
    # ------------------------------------------------------------------------
    # ANÁLISIS POR CATEGORÍAS FUNCIONALES
    # ------------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("RESUMEN POR CATEGORÍAS:")
    print("=" * 60)
    
    # Calcula porcentajes de disponibilidad por cada categoría
    for category, modules in categories.items():
        # Cuenta módulos disponibles en esta categoría
        available = sum(1 for m in modules if results.get(m, False))
        total = len(modules)
        percentage = (available / total * 100) if total > 0 else 0
        
        # Determina el icono de estado basado en porcentaje
        if percentage == 100:
            status_icon = "✅"      # Categoría completa
        elif percentage >= 75:
            status_icon = "⚠️"      # Categoría mayormente funcional
        else:
            status_icon = "❌"      # Categoría con problemas críticos
            
        print(f"{status_icon} {category:<15}: {available}/{total} ({percentage:.0f}%)")
    
    # ------------------------------------------------------------------------
    # EVALUACIÓN GENERAL DEL SISTEMA
    # ------------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("RESUMEN GENERAL:")
    print("=" * 60)
    
    # Calcula tasa de éxito general del sistema
    success_rate = (total_success / total_checked * 100) if total_checked > 0 else 0
    print(f"✅ Dependencias disponibles: {total_success}/{total_checked}")
    print(f"📊 Tasa de éxito: {success_rate:.1f}%")
    
    # Proporciona evaluación cualitativa basada en umbrales predefinidos
    if success_rate >= 90:
        print("🎉 EXCELENTE: El proyecto está listo para ejecutarse completamente")
    elif success_rate >= 75:
        print("⚠️  BUENO: La mayoría de funcionalidades estarán disponibles")
    elif success_rate >= 50:
        print("⚠️  REGULAR: Funcionalidad básica disponible, instalar más dependencias")
    else:
        print("❌ CRÍTICO: Muchas dependencias faltantes, ejecutar instalación completa")
    
    # ------------------------------------------------------------------------
    # RECOMENDACIONES DE INSTALACIÓN ESPECÍFICAS
    # ------------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("RECOMENDACIONES DE INSTALACIÓN:")
    print("=" * 60)
    
    # Solo muestra recomendaciones si hay dependencias faltantes
    if success_rate < 90:
        print("Para instalar todas las dependencias:")
        print("1. pip install -r requirements/requirements_production.txt  # RECOMENDADO para producción")
        print("2. pip install -r requirements/requirements.txt            # COMPLETO con todas las opciones")
        print("3. pip install -r requirements/requirements_optimized.txt  # MÍNIMO para desarrollo básico")
    
    # Identifica y reporta dependencias críticas específicas que faltan
    critical_missing = [m for m in categories['CRÍTICAS'] if not results.get(m, False)]
    if critical_missing:
        print(f"\n❗ CRÍTICO: Instalar inmediatamente: {', '.join(critical_missing)}")
        print("   Sin estas dependencias el sistema no puede funcionar.")
    
    # ------------------------------------------------------------------------
    # RETORNO DE ESTADO PARA INTEGRACIÓN CI/CD
    # ------------------------------------------------------------------------
    # Retorna True si el sistema tiene suficientes dependencias para funcionar
    # Umbral: 75% - Permite funcionalidad básica aunque falten componentes opcionales
    return success_rate >= 75


# ============================================================================
# PUNTO DE ENTRADA PRINCIPAL
# ============================================================================
if __name__ == "__main__":
    """
    PUNTO DE ENTRADA DEL SCRIPT
    ============================
    
    Ejecuta la verificación de dependencias y termina con código de salida
    apropiado para integración con sistemas de CI/CD y scripts de automatización.
    
    CÓDIGOS DE SALIDA:
    ------------------
    0: Sistema funcional (≥75% de dependencias disponibles)
    1: Sistema no funcional (<75% de dependencias disponibles)
    
    USO EN SCRIPTS:
    ---------------
    ```bash
    python check_dependencies.py && echo "OK" || echo "FAIL"
    ```
    """
    success = check_dependencies()
    sys.exit(0 if success else 1)
