import 'dart:async';
import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import '../config/app_config.dart';

/// Servicio HTTP base usando Dio con timeouts, reintentos y logging en debug.
class ApiService {
	late final Dio _dio;

	ApiService() {
		final options = BaseOptions(
			baseUrl: AppConfig.apiUrl,
			connectTimeout: AppConfig.connectTimeout,
			sendTimeout: AppConfig.sendTimeout,
			receiveTimeout: AppConfig.receiveTimeout,
			headers: {
				'Content-Type': 'application/json',
				'Accept': 'application/json',
			},
		);

		_dio = Dio(options);

		if (kDebugMode) {
			_dio.interceptors.add(LogInterceptor(
				requestBody: true,
				responseBody: true,
				requestHeader: false,
				responseHeader: false,
			));
		}
	}

	Future<Response<T>> _withRetry<T>(
		Future<Response<T>> Function() action,
	) async {
		int attempts = 0;
		while (true) {
			try {
				return await action();
			} on DioException catch (e) {
				attempts++;
				final isTimeout = e.type == DioExceptionType.connectionTimeout ||
						e.type == DioExceptionType.receiveTimeout ||
						e.type == DioExceptionType.sendTimeout;
				if (attempts >= AppConfig.maxRetries || !isTimeout) rethrow;
				await Future.delayed(AppConfig.retryDelay);
			}
		}
	}

	Future<Map<String, dynamic>> getJson(String path, {Map<String, dynamic>? query}) async {
		final res = await _withRetry(() => _dio.get(path, queryParameters: query));
		return Map<String, dynamic>.from(res.data is Map ? res.data : {});
	}

	Future<Map<String, dynamic>> postJson(String path, Map<String, dynamic> body) async {
		final res = await _withRetry(() => _dio.post(path, data: body));
		return Map<String, dynamic>.from(res.data is Map ? res.data : {});
	}

	Future<Map<String, dynamic>> deleteJson(String path, {Map<String, dynamic>? body}) async {
		final res = await _withRetry(() => _dio.delete(path, data: body));
		return Map<String, dynamic>.from(res.data is Map ? res.data : {});
	}
}

