# Guía de Instalación de Prudencio

Esta guía detalla el proceso de instalación, configuración y primer arranque del sistema Prudencio, tanto para usuarios finales como para desarrolladores.

---

## 1. Requisitos Previos

- **Python:** 3.8 o superior
- **Git:** Para clonar el repositorio
- **Dependencias del sistema:**  
  - `python3-pip`, `python3-venv`
  - `libopencv-dev`, `cmake`, `ffmpeg`
  - `arduino` (para cargar código a microcontroladores)
  - `docker` y `docker-compose` (opcional, para despliegue en contenedores)
  - Otros: `build-essential`, `libssl-dev`, `libffi-dev`, `libc-dev`, etc.

---

## 2. Instalación

1. **Clona el repositorio:**
   ```bash
   git clone https://github.com/usuario/prudencio.git
   cd prudencio
   ```

2. **Ejecuta el script de instalación principal:**
   ```bash
   bash install/setup.sh
   ```

3. **(Opcional) Instala dependencias adicionales del sistema:**
   ```bash
   bash install/install_dependencies.sh
   ```

4. **Instala las dependencias de Python:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements/requirements.txt
   ```

5. **(Opcional) Instala dependencias de desarrollo:**
   Si vas a contribuir al desarrollo o ejecutar pruebas, instala también:
   ```bash
   pip install -r requirements/dev.txt
   ```

6. **Instala modelos de IA avanzados (opcional pero recomendado):**
   ```bash
   pip install torch torchvision opencv-python face_recognition deepface
   ```

---

## 3. Configuración

- Edita el archivo `config/config.json` para ajustar:
  - Puertos de comunicación
  - IPs de cámaras y microcontroladores
  - Parámetros de IA y hardware
  - Rutas de logs y datos
- Verifica que los archivos de log (`logs/debug.log`, `logs/errorctl.txt`) existan y tengan permisos de escritura.
- Si usas Docker, revisa y ajusta las variables de entorno en `docker-compose.yml`.

---

## 4. Primer Arranque

- **Activa el entorno virtual:**
  ```bash
  source venv/bin/activate
  ```
- **Inicia el backend:**
  ```bash
  python -m backend.main
  ```
- **Abre el frontend:**
  - Directamente: Abre `frontend/index.html` en tu navegador.
  - Vía backend: Accede a [http://localhost:8000/frontend/index.html](http://localhost:8000/frontend/index.html) si el backend sirve archivos estáticos.

- **Modo simulación:**  
  Para pruebas sin hardware real, ejecuta:
  ```bash
  export PRUDENCIO_SIM=true
  python -m backend.main
  ```

---

## 5. Resolución de Problemas

- Consulta los archivos de log en `logs/` para depurar errores.
- Usa los scripts en `install/` para reinstalar dependencias o reiniciar el proyecto.
- Si tienes problemas con dependencias de IA, revisa la salida de `pip` y consulta la documentación de cada paquete.
- Consulta la [Guía de Uso](usage_guide.md) para ejemplos y comandos frecuentes.
- Si usas Docker y tienes problemas de permisos, revisa los volúmenes montados y los permisos de los archivos.

---

## 6. Recursos

- [Guía de Arquitectura](architecture.md)
- [Guía de Uso](usage_guide.md)
- [Despliegue con Docker](deployment.md)
- [README general](README.md)

---