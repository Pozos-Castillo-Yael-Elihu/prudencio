import 'api_service.dart';

/// Servicio de capa de aplicación para la comunicación con el Robot.
///
/// Actúa como un *Facade* que simplifica las interacciones con la API REST,
/// manejando la serialización de comandos y la lógica de negocio básica
/// (como el mapeo de coordenadas de joystick a comandos discretos).
class RobotService {
  /// Cliente HTTP base (inyectado o instanciado directamente).
  final ApiService _api = ApiService();

  Future<Map<String, dynamic>> getStatus() async {
    // GET /api/v1/robot/status -> { status: ok, data: {...} }
    final res = await _api.getJson('/robot/status');
    return Map<String, dynamic>.from(res['data'] ?? {});
  }

  /// Convierte coordenadas de Joystick (analógico) a comandos discretos.
  ///
  /// @param x Eje horizontal (-1.0 a 1.0)
  /// @param y Eje vertical (-1.0 a 1.0)
  /// @param speed Factor de velocidad (0.0 a 1.0)
  ///
  /// LOGICA DE MAPEO:
  /// Divide el plano cartesiano en 4 cuadrantes principales.
  /// Prioriza el eje con mayor magnitud absoluta para determinar la dirección.
  Future<Map<String, dynamic>> sendMovement(double x, double y, double speed) async {
    // TODO: Implementar control proporcional real si el firmware lo soporta en el futuro.
    // Actualmente el backend espera comandos discretos (forward, left, etc).
    
    String direction = 'stop';
    // Determinar eje dominante
    if (y.abs() >= x.abs()) {
      if (y > 0) direction = 'forward';  // Joystick arriba es positivo en algunas libs, verificar
      if (y < 0) direction = 'backward';
    } else {
      if (x > 0) direction = 'right';
      if (x < 0) direction = 'left';
    }
    
    // Normalizar velocidad a entero 0-100
    final body = {
      'direction': direction,
      'speed': (speed * 100).clamp(0, 100).toInt(),
      'duration': null, // null indica movimiento continuo hasta parada
    };
    return await _api.postJson('/robot/move', body);
  }

  Future<Map<String, dynamic>> sendDirection(String direction, {int speed = 50}) async {
    final body = {
      'command': 'move_$direction',
      'params': {'speed': speed},
      'timeout': 5.0,
    };
    return await _api.postJson('/robot/command', body);
  }

  Future<Map<String, dynamic>> setSpeed(double speed) async {
    final body = {
      'command': 'set_speed',
      'params': { 'speed': (speed * 100).clamp(0, 100).toInt() },
      'timeout': 5.0,
    };
    return await _api.postJson('/robot/command', body);
  }

  Future<Map<String, dynamic>> sendCommand(String command) async {
    final body = {
      'command': command,
      'params': {},
      'timeout': 5.0,
    };
    return await _api.postJson('/robot/command', body);
  }

  Future<Map<String, dynamic>> speak(String text, {String language = 'es', double speed = 1.0}) async {
    final body = {
      'text': text,
      'language': language,
      'speed': speed,
    };
    return await _api.postJson('/tts/speak', body);
  }

  Future<Map<String, dynamic>> iaStatus() async {
    return await _api.getJson('/ia/status');
  }

  Future<Map<String, dynamic>> iaDetect() async {
    return await _api.getJson('/ia/detect');
  }
}
