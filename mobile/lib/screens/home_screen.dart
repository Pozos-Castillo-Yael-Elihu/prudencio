/*
 * PRUDENCIO ROBOT - PANTALLA PRINCIPAL (HOME)
 * ==========================================
 * 
 * Pantalla de inicio que muestra el estado general del robot,
 * accesos rápidos a funciones principales y información
 * del sistema en tiempo real.
 * 
 * FUNCIONALIDADES:
 * ----------------
 * - Estado en tiempo real del robot
 * - Accesos rápidos a modos de control
 * - Información de conectividad
 * - Estadísticas básicas del sistema
 * - Notificaciones y alertas
 * - Panel de navegación rápida
 * 
 * AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
 * VERSIÓN: 3.0
 * FECHA: Agosto 2025
 * LICENCIA: MIT
 */

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_staggered_grid_view/flutter_staggered_grid_view.dart';
import '../providers/robot_provider.dart';
import '../providers/app_state_provider.dart';
import '../widgets/status_card.dart';
import '../widgets/quick_action_card.dart';
import '../widgets/connection_indicator.dart';
import '../widgets/animated_robot_avatar.dart';
import '../config/theme_config.dart';

/**
 * PANTALLA PRINCIPAL DE LA APLICACIÓN
 * ===================================
 * 
 * Widget principal que presenta la interfaz de inicio con
 * información del robot y accesos rápidos.
 */
class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({Key? key}) : super(key: key);

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

/**
 * ESTADO DE LA PANTALLA PRINCIPAL
 * ===============================
 * 
 * Maneja el estado local de la pantalla de inicio y
 * las interacciones del usuario.
 */
class _HomeScreenState extends ConsumerState<HomeScreen>
    with TickerProviderStateMixin {
  
  late AnimationController _animationController;
  late Animation<double> _fadeAnimation;
  late Animation<Offset> _slideAnimation;
  
  @override
  void initState() {
    super.initState();
    
    // Inicializar animaciones
    _animationController = AnimationController(
      duration: const Duration(milliseconds: 1200),
      vsync: this,
    );
    
    _fadeAnimation = Tween<double>(
      begin: 0.0,
      end: 1.0,
    ).animate(CurvedAnimation(
      parent: _animationController,
      curve: Curves.easeOutCubic,
    ));
    
    _slideAnimation = Tween<Offset>(
      begin: const Offset(0, 0.5),
      end: Offset.zero,
    ).animate(CurvedAnimation(
      parent: _animationController,
      curve: Curves.easeOutCubic,
    ));
    
    // Iniciar animación
    _animationController.forward();
  }
  
  @override
  void dispose() {
    _animationController.dispose();
    super.dispose();
  }

  /**
   * CONSTRUIR INTERFAZ PRINCIPAL
   * ============================
   * 
   * Construye la interfaz de usuario de la pantalla de inicio.
   */
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(
          gradient: ThemeConfig.backgroundGradient,
        ),
        child: SafeArea(
          child: FadeTransition(
            opacity: _fadeAnimation,
            child: SlideTransition(
              position: _slideAnimation,
              child: RefreshIndicator(
                onRefresh: _refreshData,
                color: ThemeConfig.primaryColor,
                child: SingleChildScrollView(
                  physics: const BouncingScrollPhysics(),
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      _buildHeader(context),
                      const SizedBox(height: 24),
                      _buildQuickActions(context),
                      const SizedBox(height: 24),
                      _buildAboutInfo(context),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  /**
   * CONSTRUIR HEADER DE LA PANTALLA
   * ===============================
   * 
   * Crea el encabezado con saludo, avatar del robot y indicador de conexión.
   */
  Widget _buildHeader(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: ThemeConfig.cardGradient,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.3),
            blurRadius: 15,
            offset: const Offset(0, 5),
          ),
        ],
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  _getGreeting(),
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    color: Colors.grey.shade300,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  'Bienvenido a Prudencio',
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                    fontWeight: FontWeight.bold,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  'Control y monitoreo del robot',
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    color: Colors.grey.shade400,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 16),
          Container(
            width: 80,
            height: 80,
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [ThemeConfig.primaryColor, ThemeConfig.secondaryColor],
              ),
              shape: BoxShape.circle,
              boxShadow: [
                BoxShadow(
                  color: ThemeConfig.primaryColor.withOpacity(0.3),
                  blurRadius: 10,
                  offset: const Offset(0, 5),
                ),
              ],
            ),
            child: const Icon(
              Icons.android,
              color: Colors.white,
              size: 40,
            ),
          ),
        ],
      ),
    );
  }

  /**
   * CONSTRUIR ACCIONES RÁPIDAS
   * ===========================
   * 
   * Crea la cuadrícula de acciones rápidas para control del robot.
   */
  Widget _buildQuickActions(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Acciones Rápidas',
          style: Theme.of(context).textTheme.headlineSmall?.copyWith(
            fontWeight: FontWeight.bold,
            color: Colors.white,
          ),
        ),
        const SizedBox(height: 16),
        StaggeredGrid.count(
          crossAxisCount: 2,
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          children: [
            StaggeredGridTile.count(
              crossAxisCellCount: 1,
              mainAxisCellCount: 1,
              child: QuickActionCard(
                title: 'Control Manual',
                icon: Icons.gamepad,
                gradient: const LinearGradient(
                  colors: [Color(0xFF667eea), Color(0xFF764ba2)],
                ),
                onTap: () => Navigator.pushNamed(context, '/control'),
              ),
            ),
            StaggeredGridTile.count(
              crossAxisCellCount: 1,
              mainAxisCellCount: 1,
              child: QuickActionCard(
                title: 'Estado',
                icon: Icons.monitor_heart,
                gradient: const LinearGradient(
                  colors: [Color(0xFF11998e), Color(0xFF38ef7d)],
                ),
                onTap: () => Navigator.pushNamed(context, '/status'),
              ),
            ),
            StaggeredGridTile.count(
              crossAxisCellCount: 1,
              mainAxisCellCount: 1,
              child: QuickActionCard(
                title: 'Modo IA',
                icon: Icons.psychology,
                gradient: const LinearGradient(
                  colors: [Color(0xFFf093fb), Color(0xFFf5576c)],
                ),
                onTap: () => Navigator.pushNamed(context, '/ai'),
              ),
            ),
            StaggeredGridTile.count(
              crossAxisCellCount: 1,
              mainAxisCellCount: 1,
              child: QuickActionCard(
                title: 'Cámara',
                icon: Icons.videocam,
                gradient: const LinearGradient(
                  colors: [Color(0xFF4facfe), Color(0xFF00f2fe)],
                ),
                onTap: () => Navigator.pushNamed(context, '/camera'),
              ),
            ),
            StaggeredGridTile.count(
              crossAxisCellCount: 2,
              mainAxisCellCount: 1,
              child: QuickActionCard(
                title: 'Configuración',
                icon: Icons.settings,
                gradient: const LinearGradient(
                  colors: [Color(0xFF43e97b), Color(0xFF38f9d7)],
                ),
                onTap: () => Navigator.pushNamed(context, '/settings'),
              ),
            ),
          ],
        ),
      ],
    );
  }

  /**
   * CONSTRUIR INFORMACIÓN ACERCA DE
   * ===============================
   * 
   * Muestra información de la aplicación con estilo moderno.
   */
  Widget _buildAboutInfo(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: ThemeConfig.cardGradient,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.2),
            blurRadius: 10,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                Icons.info_outline,
                color: ThemeConfig.accentColor,
                size: 24,
              ),
              const SizedBox(width: 8),
              Text(
                'Acerca de la Aplicación',
                style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  fontWeight: FontWeight.bold,
                  color: Colors.white,
                ),
              ),
              const Spacer(),
              IconButton(
                icon: const Icon(Icons.info_outline, color: Colors.white),
                onPressed: () => _showAboutDialog(context),
              ),
            ],
          ),
          const SizedBox(height: 16),
          _buildInfoRow('Versión', '3.0'),
          _buildInfoRow('Desarrollador', 'YoyobubuXD'),
          _buildInfoRow('Plataforma', 'Flutter/Dart'),
          _buildInfoRow('Licencia', 'MIT'),
          const SizedBox(height: 12),
          Text(
            'App de control y monitoreo para el robot Prudencio. '
            'Permite controlar el robot, ver su estado, enviar texto a voz y más.',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: Colors.grey.shade300,
              height: 1.4,
            ),
          ),
        ],
      ),
    );
  }

  /**
   * CONSTRUIR FILA DE INFORMACIÓN
   * =============================
   * 
   * Crea una fila con etiqueta y valor para mostrar información.
   */
  Widget _buildInfoRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: TextStyle(
              color: Colors.grey.shade300,
              fontSize: 14,
            ),
          ),
          Text(
            value,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 14,
              fontWeight: FontWeight.w500,
            ),
          ),
        ],
      ),
    );
  }

  /**
   * OBTENER SALUDO PERSONALIZADO
   * ============================
   * 
   * Retorna un saludo basado en la hora del día.
   */
  String _getGreeting() {
    final hour = DateTime.now().hour;
    if (hour < 12) {
      return 'Buenos días';
    } else if (hour < 18) {
      return 'Buenas tardes';
    } else {
      return 'Buenas noches';
    }
  }

  /**
   * MOSTRAR DIÁLOGO ACERCA DE
   * =========================
   * 
   * Muestra un diálogo con información detallada de la aplicación.
   */
  void _showAboutDialog(BuildContext context) {
    showAboutDialog(
      context: context,
      applicationName: 'Prudencio Mobile',
      applicationVersion: '3.0',
      applicationIcon: Container(
        width: 60,
        height: 60,
        decoration: BoxDecoration(
          gradient: const LinearGradient(
            colors: [ThemeConfig.primaryColor, ThemeConfig.secondaryColor],
          ),
          shape: BoxShape.circle,
        ),
        child: const Icon(
          Icons.android,
          color: Colors.white,
          size: 30,
        ),
      ),
      children: [
        const Text(
          'App de control y monitoreo para el robot Prudencio.\n'
          'Permite controlar el robot, ver su estado, enviar texto a voz y más.',
        ),
        const SizedBox(height: 16),
        const Text('Características principales:'),
        const SizedBox(height: 8),
        const Text('• Control remoto en tiempo real'),
        const Text('• Monitoreo de sensores'),
        const Text('• Integración con IA'),
        const Text('• Transmisión de video'),
        const Text('• Sistema de navegación'),
        const SizedBox(height: 16),
        const Text('Desarrollado por YoyobubuXD (Yael Elihu Pozos Castillo).'),
        const SizedBox(height: 8),
        const Text('Licencia: MIT'),
      ],
    );
  }

  /**
   * REFRESCAR DATOS
   * ===============
   * 
   * Actualiza los datos del robot y la aplicación.
   */
  Future<void> _refreshData() async {
    try {
      // Simular actualización de datos
      await Future.delayed(const Duration(seconds: 1));
      
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Datos actualizados correctamente'),
            backgroundColor: ThemeConfig.successColor,
            duration: Duration(seconds: 2),
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Error al actualizar datos: $e'),
            backgroundColor: ThemeConfig.errorColor,
          ),
        );
      }
    }
  }
        ],
      ),
      body: Center(
        child: SingleChildScrollView(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Card(
                margin: const EdgeInsets.symmetric(vertical: 18, horizontal: 24),
                child: Padding(
                  padding: const EdgeInsets.all(24.0),
                  child: Column(
                    children: [
                      Image.asset(
                        'assets/images/ieee_robotica.gif',
                        height: 120,
                        fit: BoxFit.contain,
                        errorBuilder: (_, __, ___) => const Icon(Icons.android, size: 100, color: Colors.amber),
                      ),
                      const SizedBox(height: 18),
                      const Text(
                        'Bienvenido a Prudencio Mobile',
                        style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: Colors.amber),
                        textAlign: TextAlign.center,
                      ),
                      const SizedBox(height: 10),
                      const Text(
                        'Controla y monitorea tu robot desde cualquier lugar.\n'
                        'Accede a control manual, estado del sistema, texto a voz y más.',
                        textAlign: TextAlign.center,
                        style: TextStyle(fontSize: 16, color: Colors.white70),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 18,
                runSpacing: 18,
                alignment: WrapAlignment.center,
                children: [
                  _HomeButton(
                    icon: Icons.gamepad,
                    label: 'Control Manual',
                    color: Colors.deepPurple,
                    iconSize: iconSize,
                    onTap: () => Navigator.pushNamed(context, '/control'),
                  ),
                  _HomeButton(
                    icon: Icons.monitor_heart,
                    label: 'Estado del Sistema',
                    color: Colors.amber,
                    iconSize: iconSize,
                    onTap: () => Navigator.pushNamed(context, '/status'),
                  ),
                  _HomeButton(
                    icon: Icons.record_voice_over,
                    label: 'Texto a Voz',
                    color: Colors.orange,
                    iconSize: iconSize,
                    onTap: () => Navigator.pushNamed(context, '/tts'),
                  ),
                  _HomeButton(
                    icon: Icons.settings_suggest,
                    label: 'Modos',
                    color: Colors.green,
                    iconSize: iconSize,
                    onTap: () {
                      showDialog(
                        context: context,
                        builder: (ctx) => AlertDialog(
                          title: const Text('Modos de Navegación'),
                          content: const Text(
                            'Prudencio soporta modos Manual, Automático y Demostración.\n'
                            'Puedes cambiar de modo desde el panel web o la app (próximamente).',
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
                  _HomeButton(
                    icon: Icons.info,
                    label: 'Ayuda',
                    color: Colors.blueGrey,
                    iconSize: iconSize,
                    onTap: () {
                      showDialog(
                        context: context,
                        builder: (ctx) => AlertDialog(
                          title: const Text('Ayuda'),
                          content: const Text(
                            '• Control Manual: Mueve el robot y ajusta la velocidad.\n'
                            '• Estado del Sistema: Consulta CPU, memoria, disco y uptime.\n'
                            '• Texto a Voz: Haz que el robot hable.\n'
                            '• Modos: Cambia entre manual, automático y demo.\n\n'
                            'Para más información consulta la documentación.',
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
              const SizedBox(height: 32),
              const Text(
                '© 2024 Prudencio | YoyobubuXD',
                style: TextStyle(color: Colors.white38, fontSize: 13),
              ),
              const SizedBox(height: 8),
            ],
          ),
        ),
      ),
    );
  }
}

class _HomeButton extends StatelessWidget {
  final IconData icon;
  final String label;
  final Color color;
  final double iconSize;
  final VoidCallback onTap;

  const _HomeButton({
    required this.icon,
    required this.label,
    required this.color,
    required this.iconSize,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return ElevatedButton.icon(
      icon: Icon(icon, size: iconSize, color: color),
      label: Padding(
  }
}