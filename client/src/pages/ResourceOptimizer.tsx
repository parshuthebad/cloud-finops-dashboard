import React, { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Search, Share2, Zap } from 'lucide-react';
import { apiClient, Recommendation } from '../api/client';
import { RecommendationTable } from '../components/RecommendationTable';
import { ConfirmModal } from '../components/ConfirmModal';
import { useToast } from '../context/ToastContext';

export const ResourceOptimizer: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const { showToast } = useToast();

  const providerFilter = searchParams.get('provider') || '';
  const statusFilter = searchParams.get('status') ?? 'OPEN';
  const searchQuery = searchParams.get('q') || '';

  const [recs, setRecs] = useState<Recommendation[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [pendingSingle, setPendingSingle] = useState<Recommendation | null>(null);
  const [pendingBulk, setPendingBulk] = useState(false);
  const [executing, setExecuting] = useState(false);

  const updateParam = (key: string, value: string) => {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    setSearchParams(next, { replace: true });
  };

  const fetchRecs = async () => {
    const params: Record<string, string> = {};
    if (providerFilter) params.provider = providerFilter;
    if (statusFilter) params.status = statusFilter;
    const res = await apiClient.get<Recommendation[]>('/api/recommendations', { params });
    setRecs(res.data);
    setSelectedIds([]);
  };

  useEffect(() => {
    fetchRecs();
  }, [providerFilter, statusFilter]);

  const filteredRecs = useMemo(() => {
    if (!searchQuery.trim()) return recs;
    const q = searchQuery.toLowerCase();
    return recs.filter(
      (r) =>
        r.resource_name.toLowerCase().includes(q) ||
        r.title.toLowerCase().includes(q) ||
        r.region.toLowerCase().includes(q)
    );
  }, [recs, searchQuery]);

  const totalOpenSavings = filteredRecs
    .filter((r) => r.status === 'OPEN')
    .reduce((sum, r) => sum + r.estimated_monthly_savings, 0);

  const selectedSavings = filteredRecs
    .filter((r) => selectedIds.includes(r.id))
    .reduce((sum, r) => sum + r.estimated_monthly_savings, 0);

  const handleToggleSelect = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleToggleSelectAll = () => {
    const openIds = filteredRecs.filter((r) => r.status === 'OPEN').map((r) => r.id);
    const allSelected = openIds.length > 0 && openIds.every((id) => selectedIds.includes(id));
    setSelectedIds(allSelected ? [] : openIds);
  };

  const confirmSingleApply = async () => {
    if (!pendingSingle) return;
    setExecuting(true);
    try {
      await apiClient.post(`/api/recommendations/${pendingSingle.id}/apply`);
      showToast(
        `Applied ${pendingSingle.action_type} on ${pendingSingle.resource_name} (saved $${pendingSingle.estimated_monthly_savings}/mo).`,
        'success'
      );
      setPendingSingle(null);
      await fetchRecs();
    } catch {
      showToast('Failed to apply recommendation.', 'error');
    } finally {
      setExecuting(false);
    }
  };

  const confirmBulkApply = async () => {
    setExecuting(true);
    try {
      await Promise.all(selectedIds.map((id) => apiClient.post(`/api/recommendations/${id}/apply`)));
      showToast(
        `Bulk-applied ${selectedIds.length} cleanups, unlocking $${selectedSavings.toLocaleString()}/mo in savings!`,
        'success'
      );
      setPendingBulk(false);
      await fetchRecs();
    } catch {
      showToast('Some bulk actions failed. Refreshing list...', 'error');
      await fetchRecs();
    } finally {
      setExecuting(false);
    }
  };

  const handleDismiss = async (id: string) => {
    try {
      await apiClient.post(`/api/recommendations/${id}/dismiss`, {
        reason: 'Dismissed from FinOps Dashboard',
      });
      showToast('Recommendation dismissed and logged to Audit Trail.', 'info');
      await fetchRecs();
    } catch {
      showToast('Failed to dismiss recommendation.', 'error');
    }
  };

  const handleCopyShareLink = async () => {
    await navigator.clipboard.writeText(window.location.href);
    showToast('Shareable filtered URL copied to clipboard!', 'info');
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">Resource Optimizer</h2>
          <p className="text-sm text-slate-400">
            One-click & bulk idle cleanup · Open savings shown:{' '}
            <span className="text-emerald-400 font-semibold">
              ${totalOpenSavings.toLocaleString()}/mo
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search resource or region..."
              value={searchQuery}
              onChange={(e) => updateParam('q', e.target.value)}
              className="pl-9 pr-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white w-56 focus:outline-none focus:border-emerald-500"
            />
          </div>

          <select
            value={providerFilter}
            onChange={(e) => updateParam('provider', e.target.value)}
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
          >
            <option value="">All Clouds</option>
            <option value="AWS">AWS Only</option>
            <option value="AZURE">Azure Only</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => updateParam('status', e.target.value)}
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
          >
            <option value="">All Statuses</option>
            <option value="OPEN">Open</option>
            <option value="APPLIED">Applied</option>
            <option value="DISMISSED">Dismissed</option>
          </select>

          <button
            onClick={handleCopyShareLink}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 border border-slate-700 transition"
          >
            <Share2 className="w-3.5 h-3.5" /> Copy Filter Link
          </button>
        </div>
      </div>

      {selectedIds.length > 0 && (
        <div className="flex items-center justify-between p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30">
          <span className="text-sm text-emerald-200">
            <strong>{selectedIds.length}</strong> resources selected · Est. savings:{' '}
            <strong>${selectedSavings.toLocaleString()}/mo</strong>
          </span>
          <button
            onClick={() => setPendingBulk(true)}
            className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-xs transition"
          >
            <Zap className="w-3.5 h-3.5" /> Bulk Apply Selected
          </button>
        </div>
      )}

      <RecommendationTable
        recommendations={filteredRecs}
        selectedIds={selectedIds}
        onToggleSelect={handleToggleSelect}
        onToggleSelectAll={handleToggleSelectAll}
        onRequestApply={(rec) => setPendingSingle(rec)}
        onDismiss={handleDismiss}
        onResetFilters={() => setSearchParams({ status: 'OPEN' })}
      />

      <ConfirmModal
        open={Boolean(pendingSingle)}
        title={`Execute ${pendingSingle?.action_type}?`}
        description={`This will run ${pendingSingle?.action_type} on "${pendingSingle?.resource_name}" (${pendingSingle?.provider}) to save $${pendingSingle?.estimated_monthly_savings}/mo and record an immutable audit log entry.`}
        confirmLabel="Apply Save"
        loading={executing}
        onConfirm={confirmSingleApply}
        onCancel={() => setPendingSingle(null)}
      />

      <ConfirmModal
        open={pendingBulk}
        title={`Bulk-Apply ${selectedIds.length} Optimizations?`}
        description={`You are about to execute cleanup actions on ${selectedIds.length} cloud resources for $${selectedSavings.toLocaleString()}/mo in combined savings. Every action will be recorded in the Governance Audit Log.`}
        confirmLabel={`Apply All (${selectedIds.length})`}
        loading={executing}
        onConfirm={confirmBulkApply}
        onCancel={() => setPendingBulk(false)}
      />
    </div>
  );
};
