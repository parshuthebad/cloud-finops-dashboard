import React, { useEffect, useState } from 'react';
import { ArrowUpRight, ArrowDownRight, DollarSign, PiggyBank, AlertTriangle } from 'lucide-react';
import { apiClient, BreakdownItem, OverviewData, TrendPoint } from '../api/client';
import { EfficiencyGauge } from '../components/EfficiencyGauge';
import { SpendTrendChart } from '../components/SpendTrendChart';
import { CloudDonutChart } from '../components/CloudDonutChart';

export const ExecutiveOverview: React.FC = () => {
  const [overview, setOverview] = useState<OverviewData | null>(null);
  const [trends, setTrends] = useState<TrendPoint[]>([]);
  const [breakdown, setBreakdown] = useState<BreakdownItem[]>([]);
  const [error, setError] = useState<string>('');

  const loadDashboard = () => {
    setError('');
    Promise.all([
      apiClient.get<OverviewData>('/api/analytics/overview'),
      apiClient.get<TrendPoint[]>('/api/analytics/trends'),
      apiClient.get<BreakdownItem[]>('/api/analytics/breakdown'),
    ])
      .then(([ovRes, trRes, brRes]) => {
        setOverview(ovRes.data);
        setTrends(trRes.data);
        setBreakdown(brRes.data);
      })
      .catch(() => setError('Failed to load FinOps metrics. Verify the backend is running.'));
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  if (error) {
    return (
      <div className="p-5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 flex items-center justify-between">
        <span className="text-sm">{error}</span>
        <button
          onClick={loadDashboard}
          className="px-3 py-1.5 rounded-lg bg-rose-500 text-white text-xs font-semibold"
        >
          Retry
        </button>
      </div>
    );
  }

  if (!overview) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-8 w-64 bg-slate-800 rounded-lg" />
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 bg-slate-900 border border-slate-800 rounded-xl" />
          ))}
        </div>
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
          <div className="xl:col-span-2 h-80 bg-slate-900 border border-slate-800 rounded-xl" />
          <div className="h-80 bg-slate-900 border border-slate-800 rounded-xl" />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Executive FinOps Overview</h2>
        <p className="text-sm text-slate-400">
          Unified AWS & Azure cloud spend, realized savings, and efficiency posture
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-slate-400 text-xs uppercase tracking-wider">
            <span>Total Cloud Spend (30d)</span>
            <DollarSign className="w-4 h-4 text-sky-400" />
          </div>
          <p className="text-2xl font-bold text-white mt-2">
            ${overview.total_monthly_spend.toLocaleString()}
          </p>
          <div className="flex items-center gap-1 mt-2 text-xs">
            {overview.mom_change_pct >= 0 ? (
              <span className="text-rose-400 inline-flex items-center">
                <ArrowUpRight className="w-3.5 h-3.5" /> +{overview.mom_change_pct}% MoM
              </span>
            ) : (
              <span className="text-emerald-400 inline-flex items-center">
                <ArrowDownRight className="w-3.5 h-3.5" /> {overview.mom_change_pct}% MoM
              </span>
            )}
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-slate-400 text-xs uppercase tracking-wider">
            <span>Realized Savings (MTD)</span>
            <PiggyBank className="w-4 h-4 text-emerald-400" />
          </div>
          <p className="text-2xl font-bold text-emerald-400 mt-2">
            ${overview.realized_savings_mtd.toLocaleString()}
          </p>
          <p className="text-xs text-slate-400 mt-2">Approved & applied cleanup actions</p>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-slate-400 text-xs uppercase tracking-wider">
            <span>Potential Idle Savings</span>
            <AlertTriangle className="w-4 h-4 text-amber-400" />
          </div>
          <p className="text-2xl font-bold text-amber-400 mt-2">
            ${overview.potential_idle_savings.toLocaleString()}/mo
          </p>
          <p className="text-xs text-slate-400 mt-2">
            Target EOM: ${overview.target_eom_spend.toLocaleString()}
          </p>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex items-center">
          <EfficiencyGauge score={overview.finops_efficiency_score} />
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <div className="xl:col-span-2">
          <SpendTrendChart data={trends} />
        </div>
        <CloudDonutChart items={breakdown} />
      </div>
    </div>
  );
};
