import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Menu } from 'lucide-react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import { ErrorBoundary } from './components/ErrorBoundary';
import { Sidebar } from './components/Sidebar';
import { Login } from './pages/Login';
import { ExecutiveOverview } from './pages/ExecutiveOverview';
import { SpendAnalytics } from './pages/SpendAnalytics';
import { ResourceOptimizer } from './pages/ResourceOptimizer';
import { BudgetsAlerts } from './pages/BudgetsAlerts';
import { CloudAccounts } from './pages/CloudAccounts';
import { AuditLogs } from './pages/AuditLogs';

const ProtectedLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { token } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = React.useState(false);

  if (!token) return <Navigate to="/login" replace />;
  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      <Sidebar mobileOpen={mobileMenuOpen} onClose={() => setMobileMenuOpen(false)} />
      <div className="flex-1 flex flex-col min-w-0">
        <header className="lg:hidden flex items-center justify-between px-4 py-3 bg-slate-900 border-b border-slate-800">
          <span className="font-bold text-white text-sm">Cloud FinOps</span>
          <button
            onClick={() => setMobileMenuOpen((v) => !v)}
            aria-label="Toggle navigation menu"
            className="p-2 rounded-lg text-slate-300 hover:bg-slate-800"
          >
            <Menu className="w-5 h-5" />
          </button>
        </header>
        <main className="flex-1 p-4 sm:p-6 lg:p-8 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <ErrorBoundary>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<Login />} />
              <Route path="/" element={<ProtectedLayout><ExecutiveOverview /></ProtectedLayout>} />
              <Route path="/analytics" element={<ProtectedLayout><SpendAnalytics /></ProtectedLayout>} />
              <Route path="/optimizer" element={<ProtectedLayout><ResourceOptimizer /></ProtectedLayout>} />
              <Route path="/budgets" element={<ProtectedLayout><BudgetsAlerts /></ProtectedLayout>} />
              <Route path="/accounts" element={<ProtectedLayout><CloudAccounts /></ProtectedLayout>} />
              <Route path="/audit-logs" element={<ProtectedLayout><AuditLogs /></ProtectedLayout>} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </ErrorBoundary>
  );
};

export default App;
