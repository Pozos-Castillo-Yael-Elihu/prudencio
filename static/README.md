# Prudencio Static Assets

Este directorio contiene todos los recursos estáticos del proyecto Prudencio.

## Estructura de Archivos

```
static/
├── assets.css          # Estilos para assets y componentes visuales
├── images/             # Imágenes y gráficos
│   ├── logo/           # Logos del proyecto
│   ├── icons/          # Iconos del sistema
│   ├── backgrounds/    # Fondos e imágenes decorativas
│   └── placeholders/   # Imágenes placeholder
├── audio/              # Archivos de audio
│   ├── notifications/  # Sonidos de notificación
│   ├── tts/           # Archivos TTS pregrabados
│   └── effects/       # Efectos de sonido
├── fonts/             # Fuentes personalizadas
├── data/              # Datos estáticos (JSON, CSV, etc.)
└── models/            # Modelos ML/IA estáticos
```

## Convenciones de Nomenclatura

### Imágenes
- `logo-main.png` - Logo principal
- `logo-small.png` - Logo pequeño para favicon
- `icon-{nombre}.svg` - Iconos vectoriales
- `bg-{contexto}.jpg` - Imágenes de fondo
- `placeholder-{tipo}.png` - Placeholders

### Audio
- `notification-{tipo}.mp3` - Sonidos de notificación
- `tts-{idioma}-{mensaje}.wav` - TTS pregrabado
- `sfx-{efecto}.mp3` - Efectos de sonido

### Fuentes
- `{nombre}-regular.woff2` - Fuente regular
- `{nombre}-bold.woff2` - Fuente en negrita

## Optimización

### Imágenes
- PNG para logos con transparencia
- JPG para fotografías y fondos
- SVG para iconos y gráficos vectoriales
- WebP como formato alternativo moderno

### Audio
- MP3 para compatibilidad general
- WAV para calidad alta
- OGG como alternativa libre

### Tamaños Recomendados

#### Logos
- Logo principal: 512x512px
- Logo pequeño: 64x64px, 32x32px, 16x16px
- Favicon: 32x32px, 16x16px

#### Iconos
- Iconos UI: 24x24px, 32x32px
- Iconos grandes: 48x48px, 64x64px

#### Fondos
- Desktop: 1920x1080px
- Mobile: 375x667px
- Tablet: 768x1024px

## Carga de Assets

Los assets se cargan automáticamente desde este directorio cuando el servidor está corriendo. Las rutas son:

- Imágenes: `/static/images/`
- Audio: `/static/audio/`
- Fuentes: `/static/fonts/`
- CSS: `/static/assets.css`

## Assets Placeholder

Cuando no hay assets específicos disponibles, el sistema usa:

1. **CSS puro** para logos y elementos básicos
2. **Emojis** para iconos simples
3. **Gradientes** para fondos
4. **Patrones CSS** para texturas

## Contribución

Al añadir nuevos assets:

1. Seguir las convenciones de nomenclatura
2. Optimizar archivos antes de añadir
3. Proporcionar alternativas (WebP para imágenes, OGG para audio)
4. Documentar nuevos assets en este README

## Assets Pendientes

### Críticos
- [ ] Logo oficial del proyecto
- [ ] Favicon completo (múltiples tamaños)
- [ ] Iconos del sistema (SVG)

### Importantes
- [ ] Imágenes de fondo temáticas
- [ ] Sonidos de notificación
- [ ] Fuentes personalizadas

### Opcionales
- [ ] Animaciones Lottie
- [ ] Texturas adicionales
- [ ] Assets para modo oscuro

## Notas de Desarrollo

- Los assets se sirven con cache headers apropiados
- Soporte para assets responsivos (srcset)
- Lazy loading implementado para imágenes grandes
- Fallbacks CSS para assets faltantes
