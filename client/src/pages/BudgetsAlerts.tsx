import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Plus } from 'lucide-react';
import { apiClient, BudgetItem } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export const BudgetsAlerts: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const isAdmin = user?.role === 'FINOPS_ADMIN';

  const [budgets, setBudgets] = useState<BudgetItem[]>([]);
  const [name, setName] = useState('');
  const [provider, setProvider] = useState<'ALL' | 'AWS' | 'AZURE'>('ALL');
  const [limitUsd, setLimitUsd] = useState('25000');
  const [thresholdPct, setThresholdPct] = useState('80');
  const [submitting, setSubmitting] = useState(false);

  const loadBudgets = async () => {
    try {
      const res = await apiClient.get<BudgetItem[]>('/api/budgets');
      setBudgets(res.data);
    } catch {
      showToast('Failed to load budgets.', 'error');
    }
  };

  useEffect(() => {
    loadBudgets();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiClient.post('/api/budgets', {
        name,
        provider,
        monthly_limit_usd: Number(limitUsd),
        alert_threshold_pct: Number(thresholdPct),
      });
      showToast(`Budget "${name}" created and logged to Audit Trail.`, 'success');
      setName('');
      await loadBudgets();
    } catch {
      showToast('Failed to create budget. Check inputs and permissions.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Budgets & Anomaly Alerts</h2>
        <p className="text-sm text-slate-400">
          Monthly spend guardrails with automatic warning badges above threshold
        </p>
      </div>

      {isAdmin && (
        <form
          onSubmit={handleCreate}
          className="bg-slate-900 border border-slate-800 rounded-xl p-4 grid grid-cols-1 md:grid-cols-6 gap-3 items-end"
        >
          <div className="md:col-span-2">
            <label className="block text-xs text-slate-400 mb-1">Budget Name</label>
            <input
              type="text"
              required
              placeholder="e.g. Q4 Engineering Cap"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Provider</label>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value as 'ALL' | 'AWS' | 'AZURE')}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
            >
              <option value="ALL">All Clouds</option>
              <option value="AWS">AWS</option>
              <option value="AZURE">Azure</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Monthly Limit ($)</label>
            <input
              type="number"
              min="100"
              required
              value={limitUsd}
              onChange={(e) => setLimitUsd(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Alert At (%)</label>
            <input
              type="number"
              min="1"
              max="100"
              required
              value={thresholdPct}
              onChange={(e) => setThresholdPct(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-sm transition disabled:opacity-50"
          >
            <Plus className="w-4 h-4" /> {submitting ? 'Saving...' : 'Add Budget'}
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {budgets.map((b) => {
          const widthPct = Math.min(100, b.utilization_pct);
          return (
            <div key={b.id} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="text-base font-semibold text-white">{b.name}</h3>
                  <p className="text-xs text-slate-400">
                    Scope: {b.provider} · Alert Threshold: {b.alert_threshold_pct}%
                  </p>
                </div>
                {b.is_alert_triggered ? (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-500/15 text-rose-400 border border-rose-500/30">
                    <AlertTriangle className="w-3.5 h-3.5" /> Threshold Exceeded
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
                    <CheckCircle2 className="w-3.5 h-3.5" /> On Track
                  </span>
                )}
              </div>

              <div className="w-full h-3 bg-slate-800 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${
                    b.is_alert_triggered ? 'bg-rose-500' : 'bg-emerald-500'
                  }`}
                  style={{ width: `${widthPct}%` }}
                />
              </div>

              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-300">
                  Spent: <strong className="text-white">${b.current_month_spend.toLocaleString()}</strong>
                </span>
                <span className="text-slate-400">
                  Limit: ${b.monthly_limit_usd.toLocaleString()} ({b.utilization_pct}%)
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
