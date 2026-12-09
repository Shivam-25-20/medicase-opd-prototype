import React from 'react';
import { LucideIcon } from 'lucide-react';

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  variant?: 'default' | 'brand' | 'warning' | 'success';
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  variant = 'default',
}) => {
  const variantStyles = {
    default: 'bg-white border-slate-200 text-slate-900',
    brand: 'bg-brand-50/50 border-brand-200 text-brand-950',
    warning: 'bg-emergency-50/50 border-emergency-200 text-emergency-950',
    success: 'bg-emerald-50/50 border-emerald-200 text-emerald-950',
  };

  const iconBg = {
    default: 'bg-slate-100 text-slate-700',
    brand: 'bg-brand-100 text-brand-700',
    warning: 'bg-emergency-100 text-emergency-700',
    success: 'bg-emerald-100 text-emerald-700',
  };

  return (
    <div
      className={`rounded-2xl border p-5 shadow-2xs transition-all hover:shadow-xs ${variantStyles[variant]}`}
    >
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide">{title}</p>
          <p className="text-2xl sm:text-3xl font-extrabold mt-1 tracking-tight">{value}</p>
          {subtitle && <p className="text-2xs text-slate-400 mt-0.5">{subtitle}</p>}
        </div>
        <div className={`p-3 rounded-xl shrink-0 ${iconBg[variant]}`}>
          <Icon className="w-6 h-6" />
        </div>
      </div>
    </div>
  );
};

