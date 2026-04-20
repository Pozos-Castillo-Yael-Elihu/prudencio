# Estructura del Proyecto Prudencio

## 📁 Directorios Principales

```
Prudencio/
├── 📱 mobile/           # Aplicación Flutter
├── 🌐 frontend/         # Interfaz web
├── ⚙️  backend/         # Servidor FastAPI
├── �� arduino/          # Código del microcontrolador
├── 📚 docs/            # Documentación
├── 🧪 tests/           # Tests organizados por módulo
├── �� assets/          # Recursos multimedia
├── 🔧 install/         # Scripts de instalación
├── 📋 requirements/    # Dependencias
└── 🏗️  temp/           # Archivos temporales
```

## 🎯 Convenciones

- **mobile/**: Aplicación Flutter con Riverpod
- **frontend/**: React/Vue con accesibilidad WCAG 2.1
- **backend/**: FastAPI con WebSocket y MQTT
- **arduino/**: C++ para control de hardware
- **docs/**: Documentación técnica y guías
- **tests/**: Tests unitarios e integración
- **assets/**: Imágenes, videos, PDFs
- **install/**: Scripts de configuración
- **temp/**: Archivos temporales y logs

## 🚀 Comandos Rápidos

```bash
# Instalar dependencias
./install/setup.sh

# Ejecutar backend
python -m backend

# Ejecutar frontend
cd frontend && npm start

# Ejecutar mobile
cd mobile && flutter run

# Ejecutar tests
cd tests && pytest
```
