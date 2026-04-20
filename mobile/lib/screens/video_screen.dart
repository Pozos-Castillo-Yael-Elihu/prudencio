import 'package:flutter/material.dart';
import '../widgets/video_viewer.dart';
import '../config/app_config.dart';

class VideoScreen extends StatelessWidget {
  final String videoUrl;

  const VideoScreen({
    super.key,
  this.videoUrl = AppConfig.latestFrameUrl,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Vista de la Cámara del Robot'),
        actions: [
          IconButton(
            icon: const Icon(Icons.help_outline),
            tooltip: 'Ayuda',
            onPressed: () {
              showDialog(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('Ayuda - Cámara'),
                  content: const Text(
                    'Aquí puedes ver la transmisión en vivo de la cámara del robot.\n'
                    'Si la imagen no carga, verifica la conexión con el robot y el backend.',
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
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(16.0),
          child: AspectRatio(
            aspectRatio: 16 / 9,
            child: ClipRRect(
              borderRadius: BorderRadius.circular(16),
              child: VideoViewer(streamUrl: videoUrl),
            ),
          ),
        ),
      ),
    );
  }
}