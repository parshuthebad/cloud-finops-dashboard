import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('finops_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && window.location.pathname !== '/login') {
      localStorage.removeItem('finops_token');
      localStorage.removeItem('finops_user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export type UserRole = 'FINOPS_ADMIN' | 'ENGINEER' | 'VIEWER';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
}

export interface OverviewData {
  total_monthly_spend: number;
  mom_change_pct: number;
  realized_savings_mtd: number;
  potential_idle_savings: number;
  finops_efficiency_score: number;
  projected_eom_spend: number;
  target_eom_spend: number;
}

export interface TrendPoint {
  period: string;
  aws_spend: number;
  azure_spend: number;
  total_spend: number;
  budget_limit: number;
  projected_spend: number | null;
}

export interface BreakdownItem {
  provider: 'AWS' | 'AZURE';
  service_category: string;
  total_cost_usd: number;
  share_pct: number;
}

export interface Recommendation {
  id: string;
  resource_id: string;
  provider: 'AWS' | 'AZURE';
  account_name: string;
  resource_name: string;
  resource_type: string;
  region: string;
  avg_cpu_pct: number;
  is_attached: boolean;
  days_idle: number;
  monthly_cost_usd: number;
  resource_status: string;
  category: string;
  title: string;
  action_type: string;
  estimated_monthly_savings: number;
  status: 'OPEN' | 'APPROVED' | 'APPLIED' | 'DISMISSED';
  updated_at: string;
}

export interface BudgetItem {
  id: string;
  name: string;
  provider: 'ALL' | 'AWS' | 'AZURE';
  monthly_limit_usd: number;
  alert_threshold_pct: number;
  current_month_spend: number;
  utilization_pct: number;
  is_alert_triggered: boolean;
}

export interface CloudAccount {
  id: string;
  provider: 'AWS' | 'AZURE';
  account_name: string;
  external_account_id: string;
  is_simulator: boolean;
  last_synced_at: string | null;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  user_id: string;
  actor_name: string;
  actor_email: string;
  action: string;
  target_resource: string;
  details_json: Record<string, unknown>;
  created_at: string;
}

export interface LivePricingRate {
  sku: string;
  region: string;
  hourly_usd: number;
  monthly_est_usd?: number;
  source: string;
}

export interface LivePricingResponse {
  source: string;
  warning: string | null;
  rates: LivePricingRate[];
}
