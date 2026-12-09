import React from 'react';
import { CheckCircle2, Clock, AlertTriangle, FileText, Sparkles, User, Database } from 'lucide-react';

interface StatusBadgeProps {
  status: string;
  type?: 'encounter_status' | 'summary_status' | 'provenance' | 'red_flag' | 'consent';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, type = 'encounter_status' }) => {
  const norm = status.toLowerCase();

  if (type === 'red_flag' || norm === 'emergency') {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emergency-100 text-emergency-800 border border-emergency-300">
        <AlertTriangle className="w-3 h-3 text-emergency-600" />
        <span>Warning Active</span>
      </span>
    );
  }

  if (type === 'provenance') {
    if (norm.includes('patient')) {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-2xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">
          <User className="w-3 h-3 text-blue-500" />
          <span>Patient-Reported</span>
        </span>
      );
    }
    if (norm.includes('ocr')) {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-2xs font-semibold bg-purple-50 text-purple-700 border border-purple-200">
          <FileText className="w-3 h-3 text-purple-500" />
          <span>OCR-Extracted</span>
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-2xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
        <Sparkles className="w-3 h-3 text-emerald-500" />
        <span>AI-Organized</span>
      </span>
    );
  }

  if (type === 'summary_status') {
    if (norm === 'reviewed') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800 border border-emerald-300">
          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
          <span>Reviewed by Doctor</span>
        </span>
      );
    }
    if (norm === 'amended') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-indigo-100 text-indigo-800 border border-indigo-300">
          <FileText className="w-3.5 h-3.5 text-indigo-600" />
          <span>Amended</span>
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-800 border border-amber-300">
        <Clock className="w-3.5 h-3.5 text-amber-600" />
        <span>Draft (Pending Review)</span>
      </span>
    );
  }

  // Default encounter status
  if (norm === 'completed') {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-800 border border-emerald-200">
        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
        <span>Completed</span>
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-sky-100 text-sky-800 border border-sky-200">
      <Clock className="w-3.5 h-3.5 text-sky-600 animate-spin" />
      <span>In Progress</span>
    </span>
  );
};

