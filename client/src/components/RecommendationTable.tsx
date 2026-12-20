import React, { useState } from 'react';
import { CheckCircle2, XCircle, Zap } from 'lucide-react';
import { Recommendation } from '../api/client';
import { useAuth } from '../context/AuthContext';

interface RecommendationTableProps {
  recommendations: Recommendation[];
  selectedIds: string[];
  onToggleSelect: (id: string) => void;
  onToggleSelectAll: () => void;
  onRequestApply: (rec: Recommendation) => void;
  onDismiss: (id: string) => Promise<void>;
  onResetFilters?: () => void;
}

export const RecommendationTable: React.FC<RecommendationTableProps> = ({
  recommendations,
  selectedIds,
  onToggleSelect,
  onToggleSelectAll,
  onRequestApply,
  onDismiss,
  onResetFilters,
}) => {
  const { canOptimize } = useAuth();
  const [busyId, setBusyId] = useState<string | null>(null);

  const openRecs = recommendations.filter((r) => r.status === 'OPEN');
  const allOpenSelected =
    openRecs.length > 0 && openRecs.every((r) => selectedIds.includes(r.id));

  const handleDismiss = async (id: string) => {
    setBusyId(id);
    try {
      await onDismiss(id);
    } finally {
      setBusyId(null);
    }
  };

  if (recommendations.length === 0) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-10 text-center space-y-3">
        <p className="text-base font-semibold text-white">No matching recommendations</p>
        <p className="text-sm text-slate-400">
          Try adjusting your cloud provider, status, or search query.
        </p>
        {onResetFilters && (
          <button
            onClick={onResetFilters}
            className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm text-emerald-300 font-medium transition"
          >
            Reset All Filters
          </button>
        )}
      </div>
    );
  }

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400 bg-slate-900/60">
              {canOptimize && (
                <th className="py-3.5 px-4 w-10">
                  <input
                    type="checkbox"
                    checked={allOpenSelected}
                    onChange={onToggleSelectAll}
                    aria-label="Select all open recommendations"
                    className="rounded border-slate-600 bg-slate-950 text-emerald-500"
                  />
                </th>
              )}
              <th className="py-3.5 px-4">Cloud</th>
              <th className="py-3.5 px-4">Resource</th>
              <th className="py-3.5 px-4">Idle Signal</th>
              <th className="py-3.5 px-4">Recommendation</th>
              <th className="py-3.5 px-4 text-right">Est. Monthly Savings</th>
              <th className="py-3.5 px-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80 text-sm">
            {recommendations.map((rec) => (
              <tr key={rec.id} className="hover:bg-slate-800/40 transition">
                {canOptimize && (
                  <td className="py-3.5 px-4">
                    {rec.status === 'OPEN' && (
                      <input
                        type="checkbox"
                        checked={selectedIds.includes(rec.id)}
                        onChange={() => onToggleSelect(rec.id)}
                        aria-label={`Select ${rec.resource_name}`}
                        className="rounded border-slate-600 bg-slate-950 text-emerald-500"
                      />
                    )}
                  </td>
                )}
                <td className="py-3.5 px-4">
                  <span
                    className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                      rec.provider === 'AWS'
                        ? 'bg-amber-500/15 text-amber-300 border border-amber-500/30'
                        : 'bg-sky-500/15 text-sky-300 border border-sky-500/30'
                    }`}
                  >
                    {rec.provider}
                  </span>
                </td>
                <td className="py-3.5 px-4">
                  <p className="font-medium text-white">{rec.resource_name}</p>
                  <p className="text-xs text-slate-400">
                    {rec.resource_type} · {rec.region}
                  </p>
                </td>
                <td className="py-3.5 px-4 text-xs text-slate-300">
                  {rec.resource_type === 'EBS_VOLUME' ? (
                    <span className="text-rose-300">Unattached ({rec.days_idle}d)</span>
                  ) : rec.resource_type === 'BLOB_STORAGE' ? (
                    <span className="text-amber-300">Unaccessed ({rec.days_idle}d)</span>
                  ) : (
                    <span className="text-amber-300">
                      {rec.avg_cpu_pct}% CPU ({rec.days_idle}d)
                    </span>
                  )}
                </td>
                <td className="py-3.5 px-4">
                  <p className="text-slate-200">{rec.title}</p>
                  <span className="text-[11px] text-slate-400">{rec.action_type}</span>
                </td>
                <td className="py-3.5 px-4 text-right font-semibold text-emerald-400">
                  ${rec.estimated_monthly_savings.toLocaleString()}/mo
                </td>
                <td className="py-3.5 px-4 text-right">
                  {rec.status === 'OPEN' ? (
                    canOptimize ? (
                      <div className="inline-flex items-center gap-2">
                        <button
                          onClick={() => onRequestApply(rec)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-500 hover:bg-emerald-400 text-slate-950 transition"
                        >
                          <Zap className="w-3.5 h-3.5" />
                          Apply Save
                        </button>
                        <button
                          disabled={busyId === rec.id}
                          onClick={() => handleDismiss(rec.id)}
                          className="px-2.5 py-1.5 rounded-lg text-xs text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
                        >
                          Dismiss
                        </button>
                      </div>
                    ) : (
                      <span className="text-xs text-slate-500">Read-Only</span>
                    )
                  ) : rec.status === 'APPLIED' ? (
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-400">
                      <CheckCircle2 className="w-4 h-4" /> Applied
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-xs text-slate-400">
                      <XCircle className="w-4 h-4" /> Dismissed
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
