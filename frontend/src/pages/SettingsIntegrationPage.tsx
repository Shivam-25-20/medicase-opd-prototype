import React, { useEffect, useState } from 'react';
import { Network, ShieldAlert, XCircle, Clock } from 'lucide-react';
import { api } from '../services/api';
import { IntegrationModuleStatus } from '../types';

export const SettingsIntegrationPage: React.FC = () => {
  const [integrations, setIntegrations] = useState<IntegrationModuleStatus[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setIsLoading(true);
    setError(null);
    api.getIntegrationsStatus()
      .then(setIntegrations)
      .catch((err: any) => {
        console.error('Failed to load integration status:', err);
        setError(err.message || 'Unable to load integration registry.');
      })
      .finally(() => setIsLoading(false));
  }, []);

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight flex items-center gap-2.5">
          <Network className="w-7 h-7 text-brand-700" />
          Integration & Health Gateway Status
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-1">
          Explicit demonstration registry showing connection status for national health architectures and hospital systems.
        </p>
      </div>

      {/* Prominent Non-Connection Notice */}
      <div className="bg-amber-50 border-2 border-amber-300 rounded-2xl p-5 sm:p-6 text-amber-950 space-y-2 shadow-2xs">
        <div className="flex items-center gap-2 font-bold text-sm text-amber-900 uppercase tracking-wide">
          <ShieldAlert className="w-5 h-5 text-amber-700 shrink-0" />
          Mandatory Architecture & Non-Integration Notice
        </div>
        <p className="text-xs text-amber-800 leading-relaxed">
          MediCare is an educational demonstration prototype. It is <strong>NOT</strong> connected to the live
          National Health Authority (NHA) Ayushman Bharat Digital Mission (ABDM) Gateway, live ABHA M1/M2/M3
          APIs, or commercial hospital EMRs. All synthetic patient references (e.g. <code>SYN-P-XXXX</code>) are
          strictly isolated and non-identifiable.
        </p>
      </div>

      {/* Integration Registry Grid */}
      <div className="space-y-4">
        <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
          External Gateway Status Registry
        </h3>

        {isLoading ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-xs text-slate-500">
            <Clock className="w-6 h-6 animate-spin text-brand-600 mx-auto mb-2" />
            Loading gateway status...
          </div>
        ) : error ? (
          <div role="alert" className="bg-emergency-50 border border-emergency-200 rounded-2xl p-5 text-xs text-emergency-800">
            {error}
          </div>
        ) : (
        <div className="grid grid-cols-1 gap-4">
          {integrations.map((item) => (
            <div
              key={item.id}
              className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-2xs space-y-3"
            >
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <span className="text-3xs uppercase font-extrabold tracking-wider bg-slate-100 text-slate-600 px-2 py-0.5 rounded border border-slate-200">
                    {item.category}
                  </span>
                  <h4 className="text-base font-bold text-slate-900 mt-1">{item.name}</h4>
                </div>

                <div className="flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-amber-100 text-amber-900 border border-amber-300 self-start sm:self-auto">
                  <XCircle className="w-3.5 h-3.5 text-amber-700" />
                  <span>{item.status}</span>
                </div>
              </div>

              <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
                {item.details}
              </p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2 text-2xs">
                <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 space-y-1">
                  <span className="font-bold text-slate-700 block">Production Integration Roadmap:</span>
                  <p className="text-slate-600">{item.future_architecture_notes}</p>
                </div>

                <div className="bg-slate-900 text-slate-300 p-3 rounded-xl font-mono space-y-1">
                  <span className="font-bold text-brand-400 block font-sans text-2xs">Endpoint Adapter Spec:</span>
                  <p className="truncate text-slate-200">{item.api_endpoint_spec}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
        )}
      </div>
    </div>
  );
};

