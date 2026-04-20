import React from 'react';
import { Joystick } from 'react-joystick-component';
import { useRobotConnection } from '../hooks/useRobotConnection';
import { Zap, Mic, AlertTriangle, Play, Square } from 'lucide-react';
import clsx from 'clsx';

export const Controls = ({ className }) => {
    const { sendCommand } = useRobotConnection();

    const handleMove = (event) => {
        // Calcular dirección y velocidad basado en coordenadas X/Y
        // Joystick devuelve x, y entre -1 y 1 (o similar según config)
        // Mapear a comandos simples por ahora
        const { x, y } = event;
        const threshold = 0.2;

        // speed estimado
        const speed = Math.min(Math.round(Math.sqrt(x * x + y * y) * 100), 100);

        if (Math.abs(y) > Math.abs(x)) {
            if (y > threshold) sendCommand('forward', { speed });
            else if (y < -threshold) sendCommand('backward', { speed });
        } else {
            if (x > threshold) sendCommand('right', { speed });
            else if (x < -threshold) sendCommand('left', { speed });
        }
    };

    const handleStop = () => {
        sendCommand('stop');
    };

    return (
        <div className={clsx("flex flex-col gap-6 p-6 rounded-xl bg-slate-800/50 border border-slate-700/50 backdrop-blur-sm", className)}>
            <div className="text-sm font-medium text-slate-400 uppercase tracking-wider">Control Manual</div>

            {/* Joystick Area */}
            <div className="flex justify-center py-4">
                <Joystick
                    size={100}
                    sticky={false}
                    baseColor="#1e293b"
                    stickColor="#3b82f6"
                    move={handleMove}
                    stop={handleStop}
                />
            </div>

            {/* Action Buttons Grid */}
            <div className="grid grid-cols-2 gap-3">
                <ActionButton
                    icon={<Zap className="w-5 h-5" />}
                    label="Modo Auto"
                    onClick={() => sendCommand('auto_mode', { active: true })}
                    color="blue"
                />
                <ActionButton
                    icon={<Mic className="w-5 h-5" />}
                    label="Voz (TTS)"
                    onClick={() => {/* TODO: Open TTS modal */ }}
                    color="purple"
                />
                <ActionButton
                    icon={<Play className="w-5 h-5" />}
                    label="Demo"
                    onClick={() => sendCommand('demo_mode', { active: true })}
                    color="amber"
                />
                <ActionButton
                    icon={<AlertTriangle className="w-5 h-5" />}
                    label="Emergencia"
                    onClick={() => sendCommand('emergency_stop')}
                    color="red"
                    variant="danger"
                />
            </div>
        </div>
    );
};

const ActionButton = ({ icon, label, onClick, color, variant = 'default' }) => {
    const baseStyles = "flex items-center gap-3 px-4 py-3 rounded-lg font-medium transition-all active:scale-95";
    const variants = {
        default: "bg-slate-700 hover:bg-slate-600 text-white",
        danger: "bg-red-500/10 hover:bg-red-500/20 text-red-400 border border-red-500/20"
    };

    return (
        <button onClick={onClick} className={clsx(baseStyles, variants[variant])}>
            {icon}
            <span className="text-sm">{label}</span>
        </button>
    );
};
