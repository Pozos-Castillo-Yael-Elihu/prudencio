import 'dart:async';
import 'package:flutter/material.dart';

/// Widget simple para mostrar un stream MJPEG (como /video_feed) refrescando la imagen.
class VideoViewer extends StatefulWidget {
	final String streamUrl;
	final Duration refreshInterval;

	const VideoViewer({super.key, required this.streamUrl, this.refreshInterval = const Duration(seconds: 1)});

	@override
	State<VideoViewer> createState() => _VideoViewerState();
}

class _VideoViewerState extends State<VideoViewer> {
	late String _imageUrl;
	Timer? _timer;
	int _version = 0;

	@override
	void initState() {
		super.initState();
		_imageUrl = widget.streamUrl;
		_startTimer();
	}

	void _startTimer() {
		_timer?.cancel();
		_timer = Timer.periodic(widget.refreshInterval, (_) {
			setState(() {
				_version++;
			});
		});
	}

	@override
	void didUpdateWidget(covariant VideoViewer oldWidget) {
		super.didUpdateWidget(oldWidget);
		if (oldWidget.streamUrl != widget.streamUrl) {
			_imageUrl = widget.streamUrl;
			_version = 0;
			_startTimer();
		}
	}

	@override
	void dispose() {
		_timer?.cancel();
		super.dispose();
	}

	@override
	Widget build(BuildContext context) {
		// Cache-busting agregando un query param temporal
		final url = '$_imageUrl?ts=${DateTime.now().millisecondsSinceEpoch}&v=$_version';
		return Container(
			color: Colors.black,
			child: Image.network(
				url,
				fit: BoxFit.cover,
				gaplessPlayback: true,
				errorBuilder: (_, __, ___) => const Center(
					child: Text('No se pudo cargar el stream', style: TextStyle(color: Colors.white)),
				),
			),
		);
	}
}

