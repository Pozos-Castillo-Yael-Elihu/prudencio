import numpy as np
import tensorflow as tf
import os

class AIModels:
    @staticmethod
    def load_tflite_model(model_path):
        """
        Carga un modelo TensorFlow Lite desde un archivo .tflite.

        Args:
            model_path (str): Ruta absoluta o relativa al archivo del modelo .tflite.

        Returns:
            tf.lite.Interpreter: Intérprete de TensorFlow Lite listo para inferencia,
                                 o None si ocurre un error.
        """
        if not isinstance(model_path, str):
            print("[AIModels] Error: model_path debe ser un string.")
            return None
        if not os.path.isfile(model_path):
            print(f"[AIModels] Error: El archivo '{model_path}' no existe.")
            return None
        try:
            interpreter = tf.lite.Interpreter(model_path=model_path)
            interpreter.allocate_tensors()
            print(f"[AIModels] Modelo TFLite cargado correctamente desde '{model_path}'.")
            return interpreter
        except (ValueError, OSError) as e:
            print(f"[AIModels] Error cargando modelo TFLite: {e}")
            return None
        except Exception as e:
            print(f"[AIModels] Error inesperado al cargar modelo TFLite: {e}")
            return None

    @staticmethod
    def predict_tflite(interpreter, input_data):
        """
        Realiza una predicción utilizando un modelo TensorFlow Lite.

        Args:
            interpreter (tf.lite.Interpreter): Intérprete de TensorFlow Lite inicializado.
            input_data (np.ndarray or list): Datos de entrada compatibles con el modelo.

        Returns:
            np.ndarray: Resultado de la predicción, o None si ocurre un error.
        """
        # Validaciones de entrada
        if interpreter is None:
            print("[AIModels] Error: El intérprete TFLite es None.")
            return None
        if input_data is None:
            print("[AIModels] Error: input_data es None.")
            return None

        try:
            input_details = interpreter.get_input_details()
            output_details = interpreter.get_output_details()

            # Validación de detalles de entrada/salida
            if not input_details or not output_details:
                print("[AIModels] Error: No se encontraron detalles de entrada/salida en el modelo.")
                return None

            # Obtiene la forma esperada de entrada
            input_shape = input_details[0]['shape']
            input_dtype = input_details[0]['dtype']

            # Convierte input_data a np.ndarray del tipo correcto
            if not isinstance(input_data, np.ndarray):
                input_data = np.array(input_data, dtype=input_dtype)
            else:
                input_data = input_data.astype(input_dtype)

            # Ajusta la forma si es necesario
            if input_data.shape != tuple(input_shape):
                try:
                    input_data = np.reshape(input_data, input_shape)
                except Exception as e:
                    print(f"[AIModels] Error al ajustar la forma de input_data: {e}")
                    return None

            # Asigna el tensor de entrada
            interpreter.set_tensor(input_details[0]['index'], input_data)

            # Ejecuta la inferencia
            interpreter.invoke()

            # Obtiene el resultado de la predicción
            output_data = interpreter.get_tensor(output_details[0]['index'])

            # Validación de salida
            if output_data is None:
                print("[AIModels] Error: La salida del modelo es None.")
                return None

            return output_data

        except RuntimeError as e:
            print(f"[AIModels] Error de ejecución en la predicción TFLite: {e}")
            return None
        except ValueError as e:
            print(f"[AIModels] Error de valor en la predicción TFLite: {e}")
            return None
        except Exception as e:
            print(f"[AIModels] Error inesperado en la predicción TFLite: {e}")
            return None