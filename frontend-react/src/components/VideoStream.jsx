import React, { useState, useEffect, useRef } from 'react';
import { API_BASE_URL } from '../config';
import { AlertCircle, Camera, RefreshCw } from 'lucide-react';
import clsx from 'clsx';

export const VideoStream = ({ className }) => {
    const [error, setError] = useState(false);
    const [loading, setLoading] = useState(true);
    const imgRef = useRef(null);

    // URL del stream con timestamp para evitar cache
    const streamUrl = `${API_BASE_URL}/ia/video_stream`;

    const handleReload = () => {
        setLoading(true);
        setError(false);
        if (imgRef.current) {
            // Forzar recarga actualizando src
            imgRef.current.src = `${streamUrl}?t=${Date.now()}`;
        }
    };

    return (
        <div className={clsx("relative rounded-xl overflow-hidden bg-black aspect-video shadow-2xl border border-slate-700/50", className)}>
            {/* Indicador de carga */}
            {loading && !error && (
                <div className="absolute inset-0 flex items-center justify-center z-10 bg-slate-900/80">
                    <div className="flex flex-col items-center gap-2 animate-pulse">
                        <Camera className="w-10 h-10 text-slate-400" />
                        <span className="text-sm font-medium text-slate-400">Conectando cámara...</span>
                    </div>
                </div>
            )}

            {/* Estado de error */}
            {error && (
                <div className="absolute inset-0 flex items-center justify-center z-20 bg-slate-900/90 backdrop-blur-sm">
                    <div className="flex flex-col items-center gap-4 p-6 text-center max-w-sm">
                        <div className="p-3 bg-red-500/10 rounded-full">
                            <AlertCircle className="w-8 h-8 text-red-500" />
                        </div>
                        <div>
                            <h3 className="text-lg font-semibold text-white">Sin señal de video</h3>
                            <p className="text-sm text-slate-400 mt-1">
                                No se pudo establecer conexión con el stream de la cámara.
                            </p>
                        </div>
                        <button
                            onClick={handleReload}
                            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-lg flex items-center gap-2 transition-colors"
                        >
                            <RefreshCw className="w-4 h-4" />
                            Reintentar
                        </button>
                    </div>
                </div>
            )}

            {/* Imagen del stream */}
            <img
                ref={imgRef}
                src={streamUrl}
                alt="Robot Camera Stream"
                className={clsx(
                    "w-full h-full object-cover transition-opacity duration-500",
                    loading ? "opacity-0" : "opacity-100"
                )}
                onLoad={() => setLoading(false)}
                onError={() => {
                    setLoading(false);
                    setError(true);
                }}
            />

            {/* Overlay de información */}
            <div className="absolute top-4 left-4 flex gap-2">
                <div className="px-2 py-1 rounded bg-black/50 backdrop-blur text-xs font-mono text-green-400 border border-green-500/20 flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
                    LIVE
                </div>
                <div className="px-2 py-1 rounded bg-black/50 backdrop-blur text-xs font-mono text-white border border-white/10">
                    720p @ 30fps
                </div>
            </div>
        </div>
    );
};
