/*
 * PRUDENCIO ROBOT - PANTALLA DE CONTROL MANUAL
 * ============================================
 * 
 * Interfaz principal para el control manual del robot mediante
 * joysticks virtuales, botones de acción y controles de dirección.
 * 
 * FUNCIONALIDADES:
 * ----------------
 * - Control de movimiento direccional
 * - Ajuste de velocidad en tiempo real
 * - Visualización de video en tiempo real
 * - Botones de acción personalizados
 * - Feedback de estado y errores
 * - Interfaz intuitiva y responsive
 * 
 * AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
 * VERSIÓN: 3.0
 * FECHA: Agosto 2025
 * LICENCIA: MIT
 */

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../widgets/robot_control_pad.dart';
import '../widgets/video_viewer.dart';
import '../services/robot_service.dart';
import '../config/theme_config.dart';
import '../config/app_config.dart';

/**
 * PANTALLA DE CONTROL MANUAL
 * ==========================
 * 
 * Widget principal que proporciona controles manuales
 * para dirigir el robot con video en tiempo real.
 */
class ControlScreen extends StatefulWidget {
  const ControlScreen({super.key});

  @override
  State<ControlScreen> createState() => _ControlScreenState();
}

/**
 * ESTADO DE LA PANTALLA DE CONTROL
 * ================================
 * 
 * Maneja el estado local de los controles y la comunicación
 * con el robot.
 */
class _ControlScreenState extends State<ControlScreen>
    with TickerProviderStateMixin {
  
  // Servicios y configuración
  final RobotService robot = RobotService();
  final String videoUrl = AppConfig.latestFrameUrl;
  
  // Estado local de controles
  int speed = 50;
  bool sending = false;
  String? errorMessage;
  String? successMessage;
  bool _isControlActive = false;
  bool _emergencyMode = false;
  
  // Controladores de animación
  late AnimationController _fadeController;
  late AnimationController _slideController;
  late Animation<double> _fadeAnimation;
  late Animation<Offset> _slideAnimation;

  @override
  void initState() {
    super.initState();
    
    // Inicializar animaciones
    _fadeController = AnimationController(
      duration: const Duration(milliseconds: 800),
      vsync: this,
    );
    
    _slideController = AnimationController(
      duration: const Duration(milliseconds: 1000),
      vsync: this,
    );
    
    _fadeAnimation = Tween<double>(
      begin: 0.0,
      end: 1.0,
    ).animate(CurvedAnimation(
      parent: _fadeController,
      curve: Curves.easeOut,
    ));
    
    _slideAnimation = Tween<Offset>(
      begin: const Offset(0, 0.3),
      end: Offset.zero,
    ).animate(CurvedAnimation(
      parent: _slideController,
      curve: Curves.easeOutCubic,
    ));
    
    // Iniciar animaciones
    _fadeController.forward();
    _slideController.forward();
  }

  @override
  void dispose() {
    _fadeController.dispose();
    _slideController.dispose();
    super.dispose();
  }

  /**
   * MANEJAR COMANDO DE CONTROL
   * ==========================
   * 
   * Procesa y envía comandos de movimiento al robot.
   */
  void handleCommand(String direction) async {
    if (_emergencyMode) {
      _showErrorMessage('Control bloqueado: Modo emergencia activado');
      return;
    }
    
    setState(() {
      sending = true;
      errorMessage = null;
      successMessage = null;
    });
    
    try {
      // Feedback háptico
      HapticFeedback.lightImpact();
      
      await robot.sendDirection(direction, speed: speed);
      setState(() {
        successMessage = "Comando enviado: $direction (${speed}%)";
      });
    } catch (e) {
      setState(() {
        errorMessage = "Error: ${e.toString()}";
      });
    } finally {
      setState(() {
        sending = false;
      });
      
      // Limpiar mensajes después de 3 segundos
      Future.delayed(const Duration(seconds: 3), () {
        if (mounted) {
          setState(() {
            successMessage = null;
            errorMessage = null;
          });
        }
      });
    }
  }

  /**
   * MANEJAR PARADA DE EMERGENCIA
   * ============================
   */
  void _handleEmergencyStop() {
    setState(() {
      _emergencyMode = !_emergencyMode;
      if (_emergencyMode) {
        _isControlActive = false;
      }
    });
    
    // Feedback háptico fuerte
    HapticFeedback.heavyImpact();
    
    final message = _emergencyMode 
        ? 'Modo emergencia activado' 
        : 'Modo emergencia desactivado';
    
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: _emergencyMode 
            ? ThemeConfig.errorColor 
            : ThemeConfig.successColor,
        duration: const Duration(seconds: 3),
      ),
    );
  }

  /**
   * MOSTRAR MENSAJE DE ERROR
   * ========================
   */
  void _showErrorMessage(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: ThemeConfig.errorColor,
        duration: const Duration(seconds: 3),
      ),
    );
  }

  /**
   * CONSTRUIR INTERFAZ PRINCIPAL
   * ============================
   */
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0A0A0A),
      appBar: _buildAppBar(context),
      body: Container(
        decoration: const BoxDecoration(
          gradient: ThemeConfig.backgroundGradient,
        ),
        child: SafeArea(
          child: FadeTransition(
            opacity: _fadeAnimation,
            child: SlideTransition(
              position: _slideAnimation,
              child: Column(
                children: [
                  // Estado de conexión y controles
                  _buildConnectionStatus(),
                  
                  // Área principal
                  Expanded(
                    child: SingleChildScrollView(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        children: [
                          // Visor de video
                          _buildVideoSection(),
                          
                          const SizedBox(height: 20),
                          
                          // Controles de velocidad
                          _buildSpeedControl(),
                          
                          const SizedBox(height: 20),
                          
                          // Panel de control
                          _buildControlPanel(),
                          
                          const SizedBox(height: 20),
                          
                          // Mensajes de estado
                          _buildStatusMessages(),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  /**
   * CONSTRUIR BARRA DE APLICACIÓN
   * =============================
   */
  PreferredSizeWidget _buildAppBar(BuildContext context) {
    return AppBar(
      backgroundColor: Colors.transparent,
      elevation: 0,
      leading: IconButton(
        icon: const Icon(Icons.arrow_back, color: Colors.white),
        onPressed: () => Navigator.pop(context),
      ),
      title: const Text(
        'Control Manual',
        style: TextStyle(
          color: Colors.white,
          fontWeight: FontWeight.bold,
        ),
      ),
      actions: [
        IconButton(
          icon: Icon(
            _emergencyMode ? Icons.emergency : Icons.security,
            color: _emergencyMode ? ThemeConfig.errorColor : Colors.white,
          ),
          onPressed: _handleEmergencyStop,
        ),
        IconButton(
          icon: const Icon(Icons.settings, color: Colors.white),
          onPressed: () => _showControlSettings(context),
        ),
      ],
    );
  }

  /**
   * CONSTRUIR ESTADO DE CONEXIÓN
   * ============================
   */
  Widget _buildConnectionStatus() {
    return Container(
      margin: const EdgeInsets.all(16),
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      decoration: BoxDecoration(
        gradient: ThemeConfig.cardGradient,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          Icon(
            sending ? Icons.sync : Icons.wifi,
            color: sending 
                ? ThemeConfig.warningColor
                : ThemeConfig.successColor,
            size: 20,
          ),
          const SizedBox(width: 8),
          Text(
            sending ? 'Enviando comando...' : 'Conectado',
            style: TextStyle(
              color: sending 
                  ? ThemeConfig.warningColor
                  : ThemeConfig.successColor,
              fontWeight: FontWeight.w600,
            ),
          ),
          const Spacer(),
          if (_emergencyMode) ...[
            Icon(
              Icons.warning,
              color: ThemeConfig.errorColor,
              size: 16,
            ),
            const SizedBox(width: 4),
            Text(
              'EMERGENCIA',
              style: TextStyle(
                color: ThemeConfig.errorColor,
                fontSize: 12,
                fontWeight: FontWeight.bold,
              ),
            ),
          ] else ...[
            Text(
              'Velocidad: $speed%',
              style: const TextStyle(
                color: Colors.white,
                fontSize: 12,
              ),
            ),
          ],
        ],
      ),
    );
  }

  /**
   * CONSTRUIR SECCIÓN DE VIDEO
   * ==========================
   */
  Widget _buildVideoSection() {
    return Container(
      decoration: BoxDecoration(
        gradient: ThemeConfig.cardGradient,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.3),
            blurRadius: 15,
            offset: const Offset(0, 5),
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(16),
        child: AspectRatio(
          aspectRatio: 16 / 9,
          child: VideoViewer(
            url: videoUrl,
            isPlaying: !_emergencyMode,
          ),
        ),
      ),
    );
  }

  /**
   * CONSTRUIR CONTROL DE VELOCIDAD
   * ==============================
   */
  Widget _buildSpeedControl() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: ThemeConfig.cardGradient,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Velocidad',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                  color: ThemeConfig.primaryColor.withOpacity(0.3),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  '$speed%',
                  style: const TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          SliderTheme(
            data: SliderTheme.of(context).copyWith(
              activeTrackColor: ThemeConfig.primaryColor,
              inactiveTrackColor: ThemeConfig.primaryColor.withOpacity(0.3),
              thumbColor: ThemeConfig.primaryColor,
              overlayColor: ThemeConfig.primaryColor.withOpacity(0.2),
              thumbShape: const RoundSliderThumbShape(enabledThumbRadius: 12),
              trackHeight: 6,
            ),
            child: Slider(
              value: speed.toDouble(),
              min: 0,
              max: 100,
              divisions: 10,
              onChanged: _emergencyMode ? null : (value) {
                setState(() {
                  speed = value.round();
                });
                HapticFeedback.selectionClick();
              },
            ),
          ),
        ],
      ),
    );
  }

  /**
   * CONSTRUIR PANEL DE CONTROL
   * ==========================
   */
  Widget _buildControlPanel() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: ThemeConfig.cardGradient,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        children: [
          const Text(
            'Controles de Movimiento',
            style: TextStyle(
              color: Colors.white,
              fontSize: 16,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 20),
          RobotControlPad(
            onCommand: handleCommand,
            enabled: !_emergencyMode,
          ),
        ],
      ),
    );
  }

  /**
   * CONSTRUIR MENSAJES DE ESTADO
   * ============================
   */
  Widget _buildStatusMessages() {
    if (errorMessage == null && successMessage == null) {
      return const SizedBox.shrink();
    }
    
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: errorMessage != null 
            ? ThemeConfig.errorColor.withOpacity(0.2)
            : ThemeConfig.successColor.withOpacity(0.2),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: errorMessage != null 
              ? ThemeConfig.errorColor
              : ThemeConfig.successColor,
          width: 1,
        ),
      ),
      child: Row(
        children: [
          Icon(
            errorMessage != null ? Icons.error : Icons.check_circle,
            color: errorMessage != null 
                ? ThemeConfig.errorColor
                : ThemeConfig.successColor,
            size: 20,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              errorMessage ?? successMessage ?? '',
              style: TextStyle(
                color: errorMessage != null 
                    ? ThemeConfig.errorColor
                    : ThemeConfig.successColor,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
        ],
      ),
    );
  }

  /**
   * MOSTRAR CONFIGURACIÓN DE CONTROLES
   * ==================================
   */
  void _showControlSettings(BuildContext context) {
    showModalBottomSheet(
      context: context,
      backgroundColor: Colors.transparent,
      builder: (context) => Container(
        padding: const EdgeInsets.all(20),
        decoration: const BoxDecoration(
          gradient: ThemeConfig.cardGradient,
          borderRadius: BorderRadius.only(
            topLeft: Radius.circular(20),
            topRight: Radius.circular(20),
          ),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 40,
              height: 4,
              decoration: BoxDecoration(
                color: Colors.grey.shade600,
                borderRadius: BorderRadius.circular(2),
              ),
            ),
            const SizedBox(height: 20),
            const Text(
              'Configuración de Controles',
              style: TextStyle(
                color: Colors.white,
                fontSize: 18,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 20),
            ListTile(
              leading: const Icon(Icons.videocam, color: Colors.white),
              title: const Text(
                'Configurar Video',
                style: TextStyle(color: Colors.white),
              ),
              trailing: const Icon(Icons.arrow_forward_ios, 
                color: Colors.grey, size: 16),
              onTap: () {
                Navigator.pop(context);
                // Implementar configuración de video
              },
            ),
            ListTile(
              leading: const Icon(Icons.wifi, color: Colors.white),
              title: const Text(
                'Configurar Conexión',
                style: TextStyle(color: Colors.white),
              ),
              trailing: const Icon(Icons.arrow_forward_ios, 
                color: Colors.grey, size: 16),
              onTap: () {
                Navigator.pop(context);
                // Implementar configuración de conexión
              },
            ),
            ListTile(
              leading: const Icon(Icons.vibration, color: Colors.white),
              title: const Text(
                'Feedback Háptico',
                style: TextStyle(color: Colors.white),
              ),
              trailing: Switch(
                value: true, // Estado del feedback háptico
                onChanged: (value) {
                  // Implementar toggle de feedback
                },
                activeColor: ThemeConfig.primaryColor,
              ),
            ),
          ],
        ),
      ),
    );
  }
      });
    } catch (e) {
      setState(() {
        errorMessage = "Error al enviar comando: ${e.toString()}";
      });
    } finally {
      setState(() {
        sending = false;
      });
    }
  }

  void handleSpeed(int newSpeed) {
    setState(() => speed = newSpeed);
  }

  Widget _buildFeedbackBanner() {
    if (errorMessage != null) {
      return Container(
        margin: const EdgeInsets.symmetric(vertical: 8, horizontal: 16),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: Colors.red.shade700.withOpacity(0.9),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Row(
          children: [
            const Icon(Icons.error_outline, color: Colors.white),
            const SizedBox(width: 10),
            Expanded(child: Text(errorMessage!, style: const TextStyle(color: Colors.white))),
            IconButton(
              icon: const Icon(Icons.close, color: Colors.white),
              onPressed: () => setState(() => errorMessage = null),
              tooltip: 'Cerrar',
            ),
          ],
        ),
      );
    }
    if (successMessage != null) {
      return Container(
        margin: const EdgeInsets.symmetric(vertical: 8, horizontal: 16),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: Colors.green.shade700.withOpacity(0.9),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Row(
          children: [
            const Icon(Icons.check_circle_outline, color: Colors.white),
            const SizedBox(width: 10),
            Expanded(child: Text(successMessage!, style: const TextStyle(color: Colors.white))),
            IconButton(
              icon: const Icon(Icons.close, color: Colors.white),
              onPressed: () => setState(() => successMessage = null),
              tooltip: 'Cerrar',
            ),
          ],
        ),
      );
    }
    return const SizedBox.shrink();
  }

  @override
  Widget build(BuildContext context) {
    final double padHeight = MediaQuery.of(context).size.height * 0.38;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Control Manual del Robot'),
        actions: [
          IconButton(
            icon: const Icon(Icons.help_outline),
            tooltip: 'Ayuda',
            onPressed: () {
              showDialog(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('Ayuda - Control Manual'),
                  content: const Text(
                    '• Usa el pad para mover el robot en cualquier dirección.\n'
                    '• El botón central detiene el robot.\n'
                    '• Ajusta la velocidad con el slider.\n'
                    '• Si ocurre un error, revisa la conexión con el robot y el backend.\n'
                    '• El video muestra la cámara en tiempo real del robot.',
                  ),
                  actions: [
                    TextButton(
                      onPressed: () => Navigator.pop(ctx),
                      child: const Text('Cerrar'),
                    ),
                  ],
                ),
              );
            },
          ),
        ],
      ),
      body: Column(
        children: [
          _buildFeedbackBanner(),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            child: Card(
              elevation: 6,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
              child: Padding(
                padding: const EdgeInsets.all(12.0),
                child: Column(
                  children: [
                    const Text(
                      'Vista de la cámara del robot',
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 17, color: Colors.amber),
                    ),
                    const SizedBox(height: 8),
                    AspectRatio(
                      aspectRatio: 16 / 9,
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(12),
                        child: VideoViewer(streamUrl: videoUrl),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          Expanded(
            child: Center(
              child: SizedBox(
                height: padHeight,
                child: RobotControlPad(
                  onCommand: sending ? (_) {} : handleCommand,
                  onSpeedChanged: handleSpeed,
                  speed: speed,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}