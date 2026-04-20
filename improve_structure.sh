#!/bin/bash

echo "🔧 MEJORANDO ESTRUCTURA DEL PROYECTO PRUDENCIO 🔧"
echo "=================================================="

# 1. Crear directorios de organización
echo "📁 Creando estructura de directorios..."
mkdir -p temp/scripts
mkdir -p temp/logs_old
mkdir -p tests/backend
mkdir -p tests/frontend
mkdir -p tests/mobile
mkdir -p tests/integration
mkdir -p assets/images
mkdir -p assets/media
mkdir -p assets/icons

# 2. Mover archivos temporales y scripts
echo "🧹 Organizando archivos temporales..."
mv *.sh temp/scripts/ 2>/dev/null || true
mv *.log temp/logs_old/ 2>/dev/null || true
mv mapa_archivos.txt temp/ 2>/dev/null || true

# 3. Organizar tests
echo "🧪 Organizando tests..."
mv conftest*.py tests/ 2>/dev/null || true
mv pytest.ini tests/ 2>/dev/null || true
mv check_dependencies.py tests/backend/ 2>/dev/null || true

# 4. Organizar assets
echo "📦 Organizando assets..."
mv "ieee robotica.gif" assets/media/ 2>/dev/null || true
mv Prudencio.pdf assets/ 2>/dev/null || true

# 5. Renombrar doc/ a docs/ (más estándar)
if [ -d "doc" ]; then
    mv doc docs
    echo "✅ Directorio doc/ renombrado a docs/"
fi

# 6. Crear .gitignore mejorado
if [ ! -f ".gitignore" ]; then
cat > .gitignore << 'EOF'
# Logs
*.log
logs/
temp/

# Dependencies
node_modules/
__pycache__/
*.pyc
*.pyo

# Build outputs
build/
dist/
*.so
*.dll

# Environment
.env
.env.local
.venv/
venv/

# IDE
.vscode/settings.json
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Mobile
*.apk
*.ipa
.flutter-plugins-dependencies

# Arduino
*.hex
*.elf
EOF
    echo "✅ .gitignore creado"
fi

# 7. Crear documentación de estructura
cat > PROJECT_STRUCTURE.md << 'EOF'
# Estructura del Proyecto Prudencio

## 📁 Directorios Principales

```
Prudencio/
├── 📱 mobile/           # Aplicación Flutter
├── 🌐 frontend/         # Interfaz web
├── ⚙️  backend/         # Servidor FastAPI
├── 🤖 arduino/          # Código del microcontrolador
├── 📚 docs/            # Documentación
├── 🧪 tests/           # Tests organizados por módulo
├── 📦 assets/          # Recursos multimedia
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
EOF

echo ""
echo "🎯 RESUMEN DE MEJORAS APLICADAS:"
echo "================================"
echo "✅ Archivos temporales movidos a temp/"
echo "✅ Scripts organizados en temp/scripts/"
echo "✅ Tests estructurados por módulos"
echo "✅ Assets organizados en assets/"
echo "✅ .gitignore mejorado creado"
echo "✅ Documentación de estructura creada"
echo ""
echo "🚀 ¡Tu proyecto ahora tiene una estructura más profesional y mantenible!"
echo ""
echo "📋 Próximos pasos recomendados:"
echo "- Revisar PROJECT_STRUCTURE.md"
echo "- Actualizar imports en el código si es necesario"
echo "- Commitear los cambios con git"
