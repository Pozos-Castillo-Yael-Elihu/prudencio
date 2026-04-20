"""
Cargador opcional para PaliGemma basado en metadatos locales en models/paligemma/*.

Objetivo: desacoplar del directorio externo paligemma-keras-pali_gemma_3b_224-v4
permitiendo un uso opcional si keras/keras-hub están instalados. Si no están,
se informa por logs y se continúa sin romper el backend.

Uso:
    from backend.services.paligemma_loader import is_available, load_components
    if is_available():
        model, tokenizer, preproc = load_components(weights_path=None)

Nota: Los archivos JSON incluidos describen configuración del preset. Es posible
que se requiera keras-hub para reconstruir el pipeline completo. Este loader
intenta cargar con Keras 3 si es posible; en caso contrario, informa claramente.
"""
from __future__ import annotations
import os
import json
import logging
from typing import Optional, Any, Tuple

logger = logging.getLogger("paligemma")

# Rutas absolutas a la carpeta de modelos
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PALIGEMMA_DIR = os.path.join(BASE_DIR, "models", "paligemma")


def _read_json(path: str) -> Optional[dict]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"No se pudo leer JSON en {path}: {e}")
        return None


def is_available() -> bool:
    """Devuelve True si Keras está disponible en el entorno actual."""
    try:
        import keras  # noqa: F401
        return True
    except Exception:
        return False


def load_components(weights_path: Optional[str] = None) -> Tuple[Optional[Any], Optional[Any], Optional[Any]]:
    """
    Intenta cargar (modelo, tokenizer, preprocessor) si Keras está disponible.
    Si no es posible, devuelve (None, None, None) y registra advertencias.

    weights_path: ruta opcional a pesos (.h5 o checkpoint compatible).
    """
    # Comprobar archivos base presentes
    tok_json = os.path.join(PALIGEMMA_DIR, "tokenizer.json")
    pre_json = os.path.join(PALIGEMMA_DIR, "preprocessor.json")
    task_json = os.path.join(PALIGEMMA_DIR, "task.json")

    if not all(os.path.exists(p) for p in [tok_json, pre_json, task_json]):
        logger.warning("Metadatos PaliGemma incompletos en models/paligemma/*.json")
        return None, None, None

    # Cargar descriptores para proveer info básica aunque no haya Keras
    tok_cfg = _read_json(tok_json) or {}
    pre_cfg = _read_json(pre_json) or {}
    task_cfg = _read_json(task_json) or {}
    if not is_available():
        logger.info("Keras no está disponible; PaliGemma permanecerá desactivado.")
        logger.debug({
            "tokenizer": tok_cfg.get("name"),
            "preprocessor": pre_cfg.get("name"),
            "task": task_cfg.get("name"),
        })
        return None, None, None

    # Intento de carga con Keras 3 (puede fallar si el JSON no es un modelo serializado)
    try:
        from keras.saving import load_model
    except Exception as e:
        logger.warning(f"Keras encontrado pero sin API de carga esperada: {e}")
        return None, None, None

    model = tokenizer = preproc = None
    try:
        # Nota: estos JSON podrían no ser directamente compatibles con load_model;
        # en ese caso, el loader seguirá devolviendo None con logs claros.
        preproc = load_model(pre_json)
    except Exception as e:
        logger.info(f"Preprocessor no cargado desde JSON (esperable): {e}")

    try:
        tokenizer = load_model(tok_json)
    except Exception as e:
        logger.info(f"Tokenizer no cargado desde JSON (esperable): {e}")

    try:
        model = load_model(task_json)
        if weights_path and os.path.exists(weights_path):
            try:
                model.load_weights(weights_path)
                logger.info("Pesos adicionales de PaliGemma cargados correctamente")
            except Exception as we:
                logger.warning(f"No se pudieron cargar pesos adicionales: {we}")
    except Exception as e:
        logger.info(f"Modelo no cargado desde JSON (probablemente requiere keras-hub): {e}")

    loaded_any = any(x is not None for x in (model, tokenizer, preproc))
    if not loaded_any:
        logger.warning(
            "PaliGemma no se pudo materializar desde JSON. Instala keras-hub o usa presets Keras." \
            " Ver README en models/paligemma para más detalles."
        )

    return model, tokenizer, preproc
