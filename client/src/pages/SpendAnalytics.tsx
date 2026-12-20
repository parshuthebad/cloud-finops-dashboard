import React, { useEffect, useState } from 'react';
import { Download, Globe } from 'lucide-react';
import { apiClient, BreakdownItem, LivePricingResponse } from '../api/client';
import { useToast } from '../context/ToastContext';

export const SpendAnalytics: React.FC = () => {
  const { showToast } = useToast();
  const [items, setItems] = useState<BreakdownItem[]>([]);
  const [livePricing, setLivePricing] = useState<LivePricingResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [exportError, setExportError] = useState<string>('');

  useEffect(() => {
    Promise.all([
      apiClient.get<BreakdownItem[]>('/api/analytics/breakdown'),
      apiClient.get<LivePricingResponse>('/api/analytics/live-pricing'),
    ])
      .then(([brRes, prRes]) => {
        setItems(brRes.data);
        setLivePricing(prRes.data);
      })
      .catch(() => showToast('Failed to load spend analytics.', 'error'))
      .finally(() => setLoading(false));
  }, [showToast]);

  const handleExportCsv = async () => {
    setExportError('');
    try {
      const res = await apiClient.get('/api/exports/csv', { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'finops_cost_report.csv');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      showToast('CSV cost report downloaded.', 'success');
    } catch {
      setExportError('Failed to export CSV report. Please try again.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">Multi-Cloud Spend Analytics</h2>
          <p className="text-sm text-slate-400">
            Normalized provider & service-category cost breakdown (Last 30 Days)
          </p>
        </div>
        <button
          onClick={handleExportCsv}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-sm transition"
        >
          <Download className="w-4 h-4" /> Export CSV Report
        </button>
      </div>

      {exportError && (
        <div className="p-3.5 rounded-lg bg-rose-500/15 border border-rose-500/30 text-rose-300 text-sm">
          {exportError}
        </div>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        {loading ? (
          <div className="p-6 text-sm text-slate-400">Loading normalized spend breakdown...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <th className="py-3.5 px-5">Provider</th>
                  <th className="py-3.5 px-5">Normalized Category</th>
                  <th className="py-3.5 px-5 text-right">30-Day Spend (USD)</th>
                  <th className="py-3.5 px-5 text-right">Share of Total</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 text-sm">
                {items.map((item, idx) => (
                  <tr key={idx} className="hover:bg-slate-800/40">
                    <td className="py-3.5 px-5 font-semibold text-white">{item.provider}</td>
                    <td className="py-3.5 px-5 text-slate-300">{item.service_category}</td>
                    <td className="py-3.5 px-5 text-right font-mono text-white">
                      ${item.total_cost_usd.toLocaleString()}
                    </td>
                    <td className="py-3.5 px-5 text-right text-emerald-400">{item.share_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Live Keyless Reference Cloud Pricing Card (100% Free Public API) */}
      {livePricing && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Globe className="w-4 h-4 text-sky-400" />
              Live Public Cloud VM Reference Rates (Free Keyless API)
            </h3>
            <span className="text-xs px-2.5 py-0.5 rounded-full bg-sky-500/15 text-sky-300 border border-sky-500/30">
              Source: {livePricing.source}
            </span>
          </div>
          {livePricing.warning && (
            <p className="text-xs text-amber-300">{livePricing.warning}</p>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            {livePricing.rates.map((rate) => (
              <div
                key={rate.sku}
                className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-1"
              >
                <p className="font-mono font-semibold text-white truncate">{rate.sku}</p>
                <p className="text-slate-400">{rate.region}</p>
                <p className="text-emerald-400 font-semibold">${rate.hourly_usd}/hr</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
