import React from 'react';

interface EfficiencyGaugeProps {
  score: number;
}

export const EfficiencyGauge: React.FC<EfficiencyGaugeProps> = ({ score }) => {
  const radius = 34;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const strokeDashoffset = circumference - (clamped / 100) * circumference;

  const colorClass =
    clamped >= 90 ? 'text-emerald-400' : clamped >= 75 ? 'text-amber-400' : 'text-rose-400';

  return (
    <div className="flex items-center gap-4">
      <div className="relative w-20 h-20 flex items-center justify-center">
        <svg className="w-20 h-20 -rotate-90" viewBox="0 0 80 80">
          <circle
            cx="40"
            cy="40"
            r={radius}
            stroke="currentColor"
            strokeWidth="7"
            fill="transparent"
            className="text-slate-800"
          />
          <circle
            cx="40"
            cy="40"
            r={radius}
            stroke="currentColor"
            strokeWidth="7"
            fill="transparent"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            className={`${colorClass} transition-all duration-700`}
          />
        </svg>
        <span className="absolute text-base font-bold text-white">{clamped.toFixed(1)}</span>
      </div>
      <div>
        <p className="text-xs uppercase tracking-wider text-slate-400">Efficiency Score</p>
        <p className="text-sm font-medium text-slate-200 mt-0.5">
          {clamped >= 90 ? 'Optimized' : clamped >= 75 ? 'Moderate Waste' : 'Action Needed'}
        </p>
      </div>
    </div>
  );
};
