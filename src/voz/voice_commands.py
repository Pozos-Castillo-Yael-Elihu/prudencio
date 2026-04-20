import speech_recognition as sr
import logging
import traceback

# Importa controladores y módulos de robot según tu arquitectura
try:
    from backend.main import robot_controller
except ImportError:
    robot_controller = None

try:
    from backend.main import automatic_mode, demo_mode
except ImportError:
    automatic_mode = None
    demo_mode = None

class VoiceCommandError(Exception):
    pass

class VoiceCommands:
    """
    Sistema robusto de reconocimiento y manejo de comandos de voz para el robot Prudencio.
    Permite definir comandos, mapearlos a acciones y reconocerlos desde el micrófono o archivos.
    """

    COMMANDS = {
        # Movimiento
        "avanza": "move_forward",
        "adelante": "move_forward",
        "retrocede": "move_backward",
        "atrás": "move_backward",
        "gira a la izquierda": "turn_left",
        "izquierda": "turn_left",
        "gira a la derecha": "turn_right",
        "derecha": "turn_right",
        "detente": "stop",
        "para": "stop",
        "alto": "stop",
        "más rápido": "increase_speed",
        "más despacio": "decrease_speed",
        "gira completamente": "turn_around",
        "gira 180 grados": "turn_around",
        "gira 90 grados a la izquierda": "turn_left_90",
        "gira 90 grados a la derecha": "turn_right_90",
        "sigue la línea": "follow_line",
        "evita obstáculos": "avoid_obstacles",
        "detente en el semáforo": "stop_at_traffic_light",
        "cruza": "cross_intersection",
        "sube la cabeza": "head_up",
        "baja la cabeza": "head_down",
        "mueve el brazo izquierdo": "move_left_arm",
        "mueve el brazo derecho": "move_right_arm",
        "centra la cabeza": "center_head",
        "mira a la izquierda": "look_left",
        "mira a la derecha": "look_right",
        "mira arriba": "look_up",
        "mira abajo": "look_down",

        # Expresión y emociones
        "sonríe": "smile",
        "haz una mueca": "make_face",
        "muestra sorpresa": "show_surprise",
        "muestra enojo": "show_angry",
        "muestra felicidad": "show_happy",
        "muestra tristeza": "show_sad",
        "saluda": "wave_hand",
        "despídete": "say_goodbye",
        "aplaude": "clap",
        "guiña un ojo": "wink",
        "haz un corazón": "make_heart",
        "haz una reverencia": "bow",

        # Interacción humana y social
        "preséntate": "introduce_yourself",
        "quién eres": "introduce_yourself",
        "cuál es tu nombre": "introduce_yourself",
        "cuántos años tienes": "say_age",
        "qué puedes hacer": "say_capabilities",
        "cuéntame un chiste": "tell_joke",
        "cuéntame algo": "tell_fact",
        "cómo estás": "say_status",
        "dime la hora": "say_time",
        "dime la fecha": "say_date",
        "qué día es hoy": "say_date",
        "qué hora es": "say_time",
        "enciende la luz": "turn_on_light",
        "apaga la luz": "turn_off_light",
        "enciende el buzzer": "turn_on_buzzer",
        "apaga el buzzer": "turn_off_buzzer",
        "hazme caso": "pay_attention",
        "sígueme": "follow_me",
        "deja de seguirme": "stop_following",

        # Instrucciones y tareas
        "inicia modo automático": "activate_automatic_mode",
        "activa modo automático": "activate_automatic_mode",
        "desactiva modo automático": "deactivate_automatic_mode",
        "inicia modo demo": "activate_demo_mode",
        "detén modo demo": "deactivate_demo_mode",
        "haz una foto": "take_picture",
        "toma una foto": "take_picture",
        "graba un video": "record_video",
        "detén el video": "stop_video",
        "lee sensores": "read_sensors",
        "muestra estado": "show_status",
        "muestra batería": "show_battery",
        "muestra temperatura": "show_temperature",
        "muestra distancia": "show_distance",
        "muestra velocidad": "show_speed",
        "muestra cámara": "show_camera",
        "haz diagnóstico": "run_diagnostics",
        "verifica componentes": "run_diagnostics",
        "modo simulado": "activate_simulation_mode",
        "modo real": "activate_real_mode",
        "actualiza": "update_system",
        "ayuda": "help",
        "manual": "help",

        # Charla y conversación
        "hola": "say_hello",
        "buenos días": "say_hello",
        "buenas tardes": "say_hello",
        "buenas noches": "say_hello",
        "adiós": "say_goodbye",
        "gracias": "say_thanks",
        "de nada": "say_you_are_welcome",
        "cómo te llamas": "introduce_yourself",
        "qué tal": "say_status",
        "cuéntame una historia": "tell_story",
        "cántame una canción": "sing_song",
        "cuéntame un dato curioso": "tell_fact",
        "cuál es tu propósito": "say_capabilities",

        # Otros comandos útiles
        "repite": "repeat_last",
        "silencio": "mute",
        "habla": "unmute",
        "reinicia": "reboot",
        "apágate": "shutdown",
        "diagnóstico": "run_diagnostics",
        "baila": "dance",
        "haz un saludo especial": "special_greeting",
        "haz una pose": "make_pose",
        "haz un sonido": "make_sound",
        "enciende ventilador": "turn_on_fan",
        "apaga ventilador": "turn_off_fan",
        "enciende alarma": "turn_on_alarm",
        "apaga alarma": "turn_off_alarm",
        "enciende cámara": "turn_on_camera",
        "apaga cámara": "turn_off_camera",
        "enciende wifi": "turn_on_wifi",
        "apaga wifi": "turn_off_wifi",
        "enciende bluetooth": "turn_on_bluetooth",
        "apaga bluetooth": "turn_off_bluetooth",
        "enciende linterna": "turn_on_flashlight",
        "apaga linterna": "turn_off_flashlight",
        "haz una pausa": "pause",
        "continúa": "resume",
        "detén todo": "stop_all",
        "despierta": "wake_up",
        "duerme": "sleep",
        "modo fiesta": "party_mode",
        "modo trabajo": "work_mode",
        "modo descanso": "rest_mode",
        "modo explorador": "explorer_mode",
        "modo patrulla": "patrol_mode",
    }

    def __init__(self, logger=None, language="es-ES"):
        self.logger = logger or logging.getLogger("VoiceCommands")
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('[%(levelname)s] %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)
        self.language = language
        self.recognizer = sr.Recognizer()
        self.microphone = None
        self.last_command = None

    def recognize_from_microphone(self, timeout=5, phrase_time_limit=6):
        try:
            if self.microphone is None:
                self.microphone = sr.Microphone()
            with self.microphone as source:
                self.logger.info("Ajustando para ruido ambiental...")
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                self.logger.info("Escuchando comando de voz...")
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            return self._recognize_audio(audio)
        except sr.WaitTimeoutError:
            self.logger.warning("No se detectó voz a tiempo.")
            return None
        except Exception as e:
            self.logger.error(f"Error en reconocimiento por micrófono: {e}\n{traceback.format_exc()}")
            return None

    def recognize_from_file(self, file_path):
        try:
            with sr.AudioFile(file_path) as source:
                audio = self.recognizer.record(source)
            return self._recognize_audio(audio)
        except Exception as e:
            self.logger.error(f"Error en reconocimiento desde archivo: {e}\n{traceback.format_exc()}")
            return None

    def _recognize_audio(self, audio):
        try:
            text = self.recognizer.recognize_google(audio, language=self.language)
            self.logger.info(f"Reconocido: '{text}'")
            command, action = self.match_command(text)
            if action:
                self.logger.info(f"Comando detectado: '{command}' -> Acción: '{action}'")
                self.last_command = (command, action)
                self.execute_action(action)
            else:
                self.logger.warning(f"Ningún comando válido detectado en: '{text}'")
            return {"text": text, "command": command, "action": action}
        except sr.UnknownValueError:
            self.logger.warning("No se pudo entender el audio.")
            return {"text": "", "command": None, "action": None}
        except sr.RequestError as e:
            self.logger.error(f"Error de servicio de reconocimiento: {e}")
            return {"text": "", "command": None, "action": None}
        except Exception as e:
            self.logger.error(f"Error inesperado en reconocimiento: {e}\n{traceback.format_exc()}")
            return {"text": "", "command": None, "action": None}

    def match_command(self, text):
        text = text.lower().strip()
        for phrase, action in self.COMMANDS.items():
            if phrase in text:
                return phrase, action
        return None, None

    def get_supported_commands(self):
        return self.COMMANDS.copy()

    def execute_action(self, action):
        """
        Ejecuta la acción asociada al comando de voz.
        """
        try:
            # Movimiento
            if action == "move_forward":
                if robot_controller: robot_controller.move_forward()
            elif action == "move_backward":
                if robot_controller: robot_controller.move_backward()
            elif action == "turn_left":
                if robot_controller: robot_controller.move_left()
            elif action == "turn_right":
                if robot_controller: robot_controller.move_right()
            elif action == "stop":
                if robot_controller: robot_controller.stop()
            elif action == "increase_speed":
                if robot_controller: robot_controller.set_speed(min(robot_controller.get_speed() + 10, 100))
            elif action == "decrease_speed":
                if robot_controller: robot_controller.set_speed(max(robot_controller.get_speed() - 10, 0))
            elif action == "turn_around":
                if robot_controller: robot_controller.turn_around()
            elif action == "turn_left_90":
                if robot_controller: robot_controller.turn_left_90()
            elif action == "turn_right_90":
                if robot_controller: robot_controller.turn_right_90()
            elif action == "follow_line":
                if robot_controller: robot_controller.follow_line()
            elif action == "avoid_obstacles":
                if robot_controller: robot_controller.avoid_obstacles()
            elif action == "stop_at_traffic_light":
                if robot_controller: robot_controller.stop_at_traffic_light()
            elif action == "cross_intersection":
                if robot_controller: robot_controller.cross_intersection()
            elif action == "head_up":
                if robot_controller: robot_controller.head_up()
            elif action == "head_down":
                if robot_controller: robot_controller.head_down()
            elif action == "move_left_arm":
                if robot_controller: robot_controller.move_left_arm()
            elif action == "move_right_arm":
                if robot_controller: robot_controller.move_right_arm()
            elif action == "center_head":
                if robot_controller: robot_controller.center_head()
            elif action == "look_left":
                if robot_controller: robot_controller.look_left()
            elif action == "look_right":
                if robot_controller: robot_controller.look_right()
            elif action == "look_up":
                if robot_controller: robot_controller.look_up()
            elif action == "look_down":
                if robot_controller: robot_controller.look_down()

            # Expresión y emociones
            elif action == "smile":
                if robot_controller: robot_controller.smile()
            elif action == "make_face":
                if robot_controller: robot_controller.make_face()
            elif action == "show_surprise":
                if robot_controller: robot_controller.show_surprise()
            elif action == "show_angry":
                if robot_controller: robot_controller.show_angry()
            elif action == "show_happy":
                if robot_controller: robot_controller.show_happy()
            elif action == "show_sad":
                if robot_controller: robot_controller.show_sad()
            elif action == "wave_hand":
                if robot_controller: robot_controller.wave_hand()
            elif action == "say_goodbye":
                if robot_controller: robot_controller.say_goodbye()
            elif action == "clap":
                if robot_controller: robot_controller.clap()
            elif action == "wink":
                if robot_controller: robot_controller.wink()
            elif action == "make_heart":
                if robot_controller: robot_controller.make_heart()
            elif action == "bow":
                if robot_controller: robot_controller.bow()

            # Interacción humana y social
            elif action == "introduce_yourself":
                if robot_controller: robot_controller.introduce_yourself()
            elif action == "say_age":
                if robot_controller: robot_controller.say_age()
            elif action == "say_capabilities":
                if robot_controller: robot_controller.say_capabilities()
            elif action == "tell_joke":
                if robot_controller: robot_controller.tell_joke()
            elif action == "tell_fact":
                if robot_controller: robot_controller.tell_fact()
            elif action == "say_status":
                if robot_controller: robot_controller.say_status()
            elif action == "say_time":
                if robot_controller: robot_controller.say_time()
            elif action == "say_date":
                if robot_controller: robot_controller.say_date()
            elif action == "turn_on_light":
                if robot_controller: robot_controller.turn_on_light()
            elif action == "turn_off_light":
                if robot_controller: robot_controller.turn_off_light()
            elif action == "turn_on_buzzer":
                if robot_controller: robot_controller.turn_on_buzzer()
            elif action == "turn_off_buzzer":
                if robot_controller: robot_controller.turn_off_buzzer()
            elif action == "pay_attention":
                if robot_controller: robot_controller.pay_attention()
            elif action == "follow_me":
                if robot_controller: robot_controller.follow_me()
            elif action == "stop_following":
                if robot_controller: robot_controller.stop_following()

            # Instrucciones y tareas
            elif action == "activate_automatic_mode":
                if automatic_mode: automatic_mode.activate()
            elif action == "deactivate_automatic_mode":
                if automatic_mode: automatic_mode.deactivate()
            elif action == "activate_demo_mode":
                if demo_mode: demo_mode.activate()
            elif action == "deactivate_demo_mode":
                if demo_mode: demo_mode.deactivate()
            elif action == "take_picture":
                if robot_controller: robot_controller.take_picture()
            elif action == "record_video":
                if robot_controller: robot_controller.record_video()
            elif action == "stop_video":
                if robot_controller: robot_controller.stop_video()
            elif action == "read_sensors":
                if robot_controller: robot_controller.read_sensors()
            elif action == "show_status":
                if robot_controller: robot_controller.show_status()
            elif action == "show_battery":
                if robot_controller: robot_controller.show_battery()
            elif action == "show_temperature":
                if robot_controller: robot_controller.show_temperature()
            elif action == "show_distance":
                if robot_controller: robot_controller.show_distance()
            elif action == "show_speed":
                if robot_controller: robot_controller.show_speed()
            elif action == "show_camera":
                if robot_controller: robot_controller.show_camera()
            elif action == "run_diagnostics":
                if robot_controller: robot_controller.run_diagnostics()
            elif action == "activate_simulation_mode":
                if robot_controller: robot_controller.activate_simulation_mode()
            elif action == "activate_real_mode":
                if robot_controller: robot_controller.activate_real_mode()
            elif action == "update_system":
                if robot_controller: robot_controller.update_system()
            elif action == "help":
                if robot_controller: robot_controller.help()

            # Charla y conversación
            elif action == "say_hello":
                if robot_controller: robot_controller.say_hello()
            elif action == "say_thanks":
                if robot_controller: robot_controller.say_thanks()
            elif action == "say_you_are_welcome":
                if robot_controller: robot_controller.say_you_are_welcome()
            elif action == "tell_story":
                if robot_controller: robot_controller.tell_story()
            elif action == "sing_song":
                if robot_controller: robot_controller.sing_song()
            elif action == "repeat_last":
                if self.last_command:
                    self.execute_action(self.last_command[1])

            # Otros comandos útiles
            elif action == "mute":
                if robot_controller: robot_controller.mute()
            elif action == "unmute":
                if robot_controller: robot_controller.unmute()
            elif action == "reboot":
                if robot_controller: robot_controller.reboot()
            elif action == "shutdown":
                if robot_controller: robot_controller.shutdown()
            elif action == "dance":
                if robot_controller: robot_controller.dance()
            elif action == "special_greeting":
                if robot_controller: robot_controller.special_greeting()
            elif action == "make_pose":
                if robot_controller: robot_controller.make_pose()
            elif action == "make_sound":
                if robot_controller: robot_controller.make_sound()
            elif action == "turn_on_fan":
                if robot_controller: robot_controller.turn_on_fan()
            elif action == "turn_off_fan":
                if robot_controller: robot_controller.turn_off_fan()
            elif action == "turn_on_alarm":
                if robot_controller: robot_controller.turn_on_alarm()
            elif action == "turn_off_alarm":
                if robot_controller: robot_controller.turn_off_alarm()
            elif action == "turn_on_camera":
                if robot_controller: robot_controller.turn_on_camera()
            elif action == "turn_off_camera":
                if robot_controller: robot_controller.turn_off_camera()
            elif action == "turn_on_wifi":
                if robot_controller: robot_controller.turn_on_wifi()
            elif action == "turn_off_wifi":
                if robot_controller: robot_controller.turn_off_wifi()
            elif action == "turn_on_bluetooth":
                if robot_controller: robot_controller.turn_on_bluetooth()
            elif action == "turn_off_bluetooth":
                if robot_controller: robot_controller.turn_off_bluetooth()
            elif action == "turn_on_flashlight":
                if robot_controller: robot_controller.turn_on_flashlight()
            elif action == "turn_off_flashlight":
                if robot_controller: robot_controller.turn_off_flashlight()
            elif action == "pause":
                if robot_controller: robot_controller.pause()
            elif action == "resume":
                if robot_controller: robot_controller.resume()
            elif action == "stop_all":
                if robot_controller: robot_controller.stop_all()
            elif action == "wake_up":
                if robot_controller: robot_controller.wake_up()
            elif action == "sleep":
                if robot_controller: robot_controller.sleep()
            elif action == "party_mode":
                if robot_controller: robot_controller.party_mode()
            elif action == "work_mode":
                if robot_controller: robot_controller.work_mode()
            elif action == "rest_mode":
                if robot_controller: robot_controller.rest_mode()
            elif action == "explorer_mode":
                if robot_controller: robot_controller.explorer_mode()
            elif action == "patrol_mode":
                if robot_controller: robot_controller.patrol_mode()
            else:
                self.logger.warning(f"Acción '{action}' no implementada o no soportada.")
        except Exception as e:
            self.logger.error(f"Error ejecutando acción '{action}': {e}\n{traceback.format_exc()}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    vc = VoiceCommands()
    print("Habla un comando (Ctrl+C para salir)...")
    while True:
        result = vc.recognize_from_microphone()
        if result and result["action"]:
            print(f"Comando: {result['command']} -> Acción: {result['action']}")
        elif result:
            print("No se reconoció un comando válido.")
        else:
            print("No se detectó voz o hubo un error.")