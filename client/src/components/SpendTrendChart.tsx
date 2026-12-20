import React from 'react';
import {
  ResponsiveContainer,
  ComposedChart,
  Area,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { TrendPoint } from '../api/client';

interface SpendTrendChartProps {
  data: TrendPoint[];
}

export const SpendTrendChart: React.FC<SpendTrendChartProps> = ({ data }) => {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
      <div className="mb-4">
        <h3 className="text-base font-semibold text-white">Multi-Cloud Spend Trend & Forecast</h3>
        <p className="text-xs text-slate-400">
          Stacked AWS vs. Azure monthly spend compared against total monthly budget
        </p>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="period" stroke="#94a3b8" fontSize={12} />
            <YAxis
              stroke="#94a3b8"
              fontSize={12}
              tickFormatter={(val) => `$${(val / 1000).toFixed(0)}k`}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#0f172a',
                borderColor: '#334155',
                borderRadius: '8px',
                color: '#f8fafc',
              }}
              formatter={(value: number) => [`$${value.toLocaleString()}`, undefined]}
            />
            <Legend />
            <Area
              type="monotone"
              dataKey="aws_spend"
              name="AWS Spend"
              stackId="cloud"
              stroke="#f59e0b"
              fill="#f59e0b"
              fillOpacity={0.28}
            />
            <Area
              type="monotone"
              dataKey="azure_spend"
              name="Azure Spend"
              stackId="cloud"
              stroke="#38bdf8"
              fill="#38bdf8"
              fillOpacity={0.28}
            />
            <Line
              type="monotone"
              dataKey="budget_limit"
              name="Monthly Budget"
              stroke="#f43f5e"
              strokeWidth={2}
              strokeDasharray="6 4"
              dot={false}
            />
            <Line
              type="monotone"
              dataKey="projected_spend"
              name="Projected EOM"
              stroke="#10b981"
              strokeWidth={2}
              dot={{ r: 5, fill: '#10b981' }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
