import React, { useEffect, useState } from 'react';
import { RefreshCw, Cloud, Plus } from 'lucide-react';
import { apiClient, CloudAccount } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export const CloudAccounts: React.FC = () => {
  const { canOptimize } = useAuth();
  const { showToast } = useToast();
  const [accounts, setAccounts] = useState<CloudAccount[]>([]);
  const [syncingId, setSyncingId] = useState<string | null>(null);

  const [provider, setProvider] = useState<'AWS' | 'AZURE'>('AWS');
  const [accountName, setAccountName] = useState('');
  const [externalId, setExternalId] = useState('');
  const [isSimulator, setIsSimulator] = useState(true);
  const [accessKey, setAccessKey] = useState('');
  const [secretKey, setSecretKey] = useState('');
  const [creating, setCreating] = useState(false);

  const loadAccounts = async () => {
    try {
      const res = await apiClient.get<CloudAccount[]>('/api/accounts');
      setAccounts(res.data);
    } catch {
      showToast('Failed to load cloud accounts.', 'error');
    }
  };

  useEffect(() => {
    loadAccounts();
  }, []);

  const handleSync = async (id: string) => {
    setSyncingId(id);
    try {
      const res = await apiClient.post(`/api/accounts/${id}/sync`);
      showToast(res.data.message, 'success');
      await loadAccounts();
    } catch {
      showToast('Cloud account sync failed.', 'error');
    } finally {
      setSyncingId(null);
    }
  };

  const handleConnectAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      const credentials = isSimulator
        ? null
        : provider === 'AWS'
        ? { aws_access_key_id: accessKey, aws_secret_access_key: secretKey, region: 'us-east-1' }
        : { client_id: accessKey, client_secret: secretKey, subscription_id: externalId };

      await apiClient.post('/api/accounts', {
        provider,
        account_name: accountName,
        external_account_id: externalId,
        is_simulator: isSimulator,
        credentials,
      });
      showToast(
        `Connected "${accountName}" (${provider}) in ${isSimulator ? 'Simulator' : 'Live'} Mode.`,
        'success'
      );
      setAccountName('');
      setExternalId('');
      setAccessKey('');
      setSecretKey('');
      await loadAccounts();
    } catch {
      showToast('Failed to connect cloud account.', 'error');
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Connected Cloud Accounts</h2>
        <p className="text-sm text-slate-400">
          Connect AWS & Azure accounts and trigger on-demand billing & idle resource scans
        </p>
      </div>

      {canOptimize && (
        <form
          onSubmit={handleConnectAccount}
          className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3"
        >
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Provider</label>
              <select
                value={provider}
                onChange={(e) => setProvider(e.target.value as 'AWS' | 'AZURE')}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
              >
                <option value="AWS">AWS</option>
                <option value="AZURE">Azure</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Account Name</label>
              <input
                type="text"
                required
                placeholder="e.g. AWS Staging"
                value={accountName}
                onChange={(e) => setAccountName(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Account / Subscription ID</label>
              <input
                type="text"
                required
                placeholder="e.g. 987654321098"
                value={externalId}
                onChange={(e) => setExternalId(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white font-mono"
              />
            </div>
            <button
              type="submit"
              disabled={creating}
              className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-sm transition disabled:opacity-50"
            >
              <Plus className="w-4 h-4" /> {creating ? 'Connecting...' : 'Connect Account'}
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-4 pt-1">
            <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={isSimulator}
                onChange={(e) => setIsSimulator(e.target.checked)}
                className="rounded border-slate-600 bg-slate-950 text-emerald-500"
              />
              Simulator Mode (Zero Cloud Bills)
            </label>

            {!isSimulator && (
              <div className="flex flex-wrap gap-3 flex-1">
                <input
                  type="text"
                  required
                  placeholder={provider === 'AWS' ? 'AWS Access Key ID' : 'Azure Client ID'}
                  value={accessKey}
                  onChange={(e) => setAccessKey(e.target.value)}
                  className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white flex-1"
                />
                <input
                  type="password"
                  required
                  placeholder={provider === 'AWS' ? 'AWS Secret Access Key' : 'Azure Client Secret'}
                  value={secretKey}
                  onChange={(e) => setSecretKey(e.target.value)}
                  className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white flex-1"
                />
              </div>
            )}
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {accounts.map((acc) => (
          <div key={acc.id} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg bg-slate-800 flex items-center justify-center">
                  <Cloud className="w-5 h-5 text-sky-400" />
                </div>
                <div>
                  <h3 className="text-base font-semibold text-white">{acc.account_name}</h3>
                  <p className="text-xs text-slate-400 font-mono">{acc.external_account_id}</p>
                </div>
              </div>

              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                {acc.is_simulator ? 'Simulator Mode' : 'Live Cloud'}
              </span>
            </div>

            <div className="flex items-center justify-between pt-3 border-t border-slate-800">
              <span className="text-xs text-slate-400">
                Last Synced:{' '}
                {acc.last_synced_at ? new Date(acc.last_synced_at).toLocaleString() : 'Never'}
              </span>

              {canOptimize && (
                <button
                  disabled={syncingId === acc.id}
                  onClick={() => handleSync(acc.id)}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-xs transition disabled:opacity-50"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${syncingId === acc.id ? 'animate-spin' : ''}`} />
                  {syncingId === acc.id ? 'Syncing...' : 'Sync Now'}
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
