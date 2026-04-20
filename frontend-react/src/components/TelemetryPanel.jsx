import React from 'react';
import { useRobotStore } from '../store/robotStore';
import { Cpu, HardDrive, Activity, Battery, Wifi, Thermometer } from 'lucide-react';
import clsx from 'clsx';

export const TelemetryPanel = ({ className }) => {
    const { systemMetrics, robotStatus, isConnected } = useRobotStore();

    return (
        <div className={clsx("grid grid-cols-2 md:grid-cols-4 gap-4", className)}>
            <MetricCard
                icon={<Activity className="w-5 h-5 text-blue-400" />}
                label="Estado"
                value={isConnected ? "Conectado" : "Desconectado"}
                subValue={isConnected ? "Online" : "Offline"}
                status={isConnected ? "success" : "error"}
            />
            <MetricCard
                icon={<Battery className="w-5 h-5 text-green-400" />}
                label="Batería"
                value={`${robotStatus.battery}%`}
                subValue="Estimado"
            />
            <MetricCard
                icon={<Cpu className="w-5 h-5 text-purple-400" />}
                label="CPU Core"
                value={`${systemMetrics.cpu}%`}
                subValue="Load"
            />
            <MetricCard
                icon={<Thermometer className="w-5 h-5 text-red-400" />}
                label="Temp"
                value={`${systemMetrics.temperature}°C`}
                subValue="System"
            />
        </div>
    );
};

const MetricCard = ({ icon, label, value, subValue, status = "neutral" }) => {
    const statusColors = {
        neutral: "bg-slate-800/50 border-slate-700/50",
        success: "bg-green-500/10 border-green-500/20",
        error: "bg-red-500/10 border-red-500/20",
        warning: "bg-amber-500/10 border-amber-500/20",
    };

    return (
        <div className={clsx("p-4 rounded-xl border backdrop-blur-sm flex flex-col gap-3", statusColors[status])}>
            <div className="flex items-center justify-between">
                <div className="p-2 rounded-lg bg-slate-900/50">{icon}</div>
                <span className="text-xs font-medium text-slate-500 uppercase">{subValue}</span>
            </div>
            <div>
                <div className="text-2xl font-bold text-white tracking-tight">{value}</div>
                <div className="text-sm text-slate-400 font-medium">{label}</div>
            </div>
        </div>
    );
};
