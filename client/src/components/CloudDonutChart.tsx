import React from 'react';
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from 'recharts';
import { BreakdownItem } from '../api/client';

interface CloudDonutChartProps {
  items: BreakdownItem[];
}

const COLORS = ['#10b981', '#38bdf8', '#f59e0b', '#a855f7', '#f43f5e', '#64748b'];

export const CloudDonutChart: React.FC<CloudDonutChartProps> = ({ items }) => {
  const categoryTotals = items.reduce<Record<string, number>>((acc, item) => {
    acc[item.service_category] = (acc[item.service_category] || 0) + item.total_cost_usd;
    return acc;
  }, {});

  const chartData = Object.entries(categoryTotals)
    .map(([name, value]) => ({ name, value: Number(value.toFixed(2)) }))
    .sort((a, b) => b.value - a.value);

  const grandTotal = chartData.reduce((sum, d) => sum + d.value, 0) || 1;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex flex-col justify-between">
      <div className="mb-3">
        <h3 className="text-base font-semibold text-white">Spend by Service Category</h3>
        <p className="text-xs text-slate-400">Normalized last 30 days across AWS & Azure</p>
      </div>

      <div className="h-52 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={chartData}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius={52}
              outerRadius={80}
              paddingAngle={3}
            >
              {chartData.map((_, idx) => (
                <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{
                backgroundColor: '#0f172a',
                borderColor: '#334155',
                borderRadius: '8px',
                color: '#f8fafc',
              }}
              formatter={(value: number) => [`$${value.toLocaleString()}`, 'Spend']}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>

      <div className="space-y-2 mt-3">
        {chartData.map((entry, idx) => (
          <div key={entry.name} className="flex items-center justify-between text-xs">
            <div className="flex items-center gap-2">
              <span
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: COLORS[idx % COLORS.length] }}
              />
              <span className="text-slate-300 font-medium">{entry.name}</span>
            </div>
            <span className="text-slate-400">
              ${entry.value.toLocaleString()} ({((entry.value / grandTotal) * 100).toFixed(1)}%)
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};
