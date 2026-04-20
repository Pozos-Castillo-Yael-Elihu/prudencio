/*
 * PRUDENCIO ROBOT - COMPONENTE DE TARJETA DE ACCIÓN RÁPIDA
 * ========================================================
 * 
 * Widget reutilizable para crear tarjetas de acciones rápidas
 * con gradientes, iconos y animaciones.
 * 
 * CARACTERÍSTICAS:
 * ----------------
 * - Gradientes personalizables
 * - Animaciones de hover y tap
 * - Iconos y texto personalizables
 * - Efectos de sombra y elevación
 * - Responsive design
 * 
 * AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
 * VERSIÓN: 3.0
 * FECHA: Agosto 2025
 * LICENCIA: MIT
 */

import 'package:flutter/material.dart';

/**
 * WIDGET DE TARJETA DE ACCIÓN RÁPIDA
 * ==================================
 * 
 * Componente reutilizable para mostrar acciones disponibles
 * en el dashboard principal.
 */
class QuickActionCard extends StatefulWidget {
  /// Título de la acción
  final String title;
  
  /// Icono a mostrar
  final IconData icon;
  
  /// Gradiente de fondo
  final LinearGradient gradient;
  
  /// Función ejecutada al tocar la tarjeta
  final VoidCallback onTap;
  
  /// Descripción opcional
  final String? description;
  
  /// Tamaño del icono
  final double iconSize;
  
  /// Altura de la tarjeta
  final double? height;

  const QuickActionCard({
    Key? key,
    required this.title,
    required this.icon,
    required this.gradient,
    required this.onTap,
    this.description,
    this.iconSize = 32,
    this.height,
  }) : super(key: key);

  @override
  State<QuickActionCard> createState() => _QuickActionCardState();
}

/**
 * ESTADO DEL WIDGET DE TARJETA DE ACCIÓN
 * ======================================
 * 
 * Maneja las animaciones y estados de la tarjeta.
 */
class _QuickActionCardState extends State<QuickActionCard>
    with SingleTickerProviderStateMixin {
  
  late AnimationController _animationController;
  late Animation<double> _scaleAnimation;
  bool _isPressed = false;

  @override
  void initState() {
    super.initState();
    
    // Configurar animaciones
    _animationController = AnimationController(
      duration: const Duration(milliseconds: 150),
      vsync: this,
    );
    
    _scaleAnimation = Tween<double>(
      begin: 1.0,
      end: 0.95,
    ).animate(CurvedAnimation(
      parent: _animationController,
      curve: Curves.easeInOut,
    ));
  }

  @override
  void dispose() {
    _animationController.dispose();
    super.dispose();
  }

  /**
   * MANEJAR GESTO DE PRESIONAR
   * ==========================
   */
  void _handleTapDown(TapDownDetails details) {
    setState(() {
      _isPressed = true;
    });
    _animationController.forward();
  }

  /**
   * MANEJAR GESTO DE LIBERAR
   * ========================
   */
  void _handleTapUp(TapUpDetails details) {
    setState(() {
      _isPressed = false;
    });
    _animationController.reverse();
    widget.onTap();
  }

  /**
   * MANEJAR CANCELACIÓN DE GESTO
   * ============================
   */
  void _handleTapCancel() {
    setState(() {
      _isPressed = false;
    });
    _animationController.reverse();
  }

  /**
   * CONSTRUIR INTERFAZ DEL WIDGET
   * =============================
   */
  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _scaleAnimation,
      builder: (context, child) {
        return Transform.scale(
          scale: _scaleAnimation.value,
          child: GestureDetector(
            onTapDown: _handleTapDown,
            onTapUp: _handleTapUp,
            onTapCancel: _handleTapCancel,
            child: Container(
              height: widget.height ?? 120,
              decoration: BoxDecoration(
                gradient: widget.gradient,
                borderRadius: BorderRadius.circular(16),
                boxShadow: [
                  BoxShadow(
                    color: widget.gradient.colors.first.withOpacity(0.3),
                    blurRadius: _isPressed ? 8 : 15,
                    offset: Offset(0, _isPressed ? 2 : 5),
                  ),
                ],
              ),
              child: Material(
                color: Colors.transparent,
                child: InkWell(
                  borderRadius: BorderRadius.circular(16),
                  onTap: widget.onTap,
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Icon(
                          widget.icon,
                          size: widget.iconSize,
                          color: Colors.white,
                        ),
                        const SizedBox(height: 8),
                        Text(
                          widget.title,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 14,
                            fontWeight: FontWeight.w600,
                          ),
                          textAlign: TextAlign.center,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                        if (widget.description != null) ...[
                          const SizedBox(height: 4),
                          Text(
                            widget.description!,
                            style: TextStyle(
                              color: Colors.white.withOpacity(0.8),
                              fontSize: 11,
                            ),
                            textAlign: TextAlign.center,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}
