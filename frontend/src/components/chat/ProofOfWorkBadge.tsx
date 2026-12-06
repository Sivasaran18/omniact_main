import React, { useState } from 'react';
import { ShieldCheck, ChevronDown, ChevronUp, FileText, CheckCircle2, AlertTriangle, Hash, Clock } from 'lucide-react';
import { ProofOfWorkRecord } from '../../types';

interface ProofOfWorkBadgeProps {
  record?: ProofOfWorkRecord;
  actionId?: string;
}

export const ProofOfWorkBadge: React.FC<ProofOfWorkBadgeProps> = ({ record }) => {
  const [expanded, setExpanded] = useState(false);

  if (!record) return null;

  const isVerified = record.status === 'verified' || record.status === 'success';

  return (
    <div className="mt-3 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#242D38] text-xs overflow-hidden transition-all shadow-subtle">
      {/* Header Bar */}
      <div
        className="px-3.5 py-2.5 flex items-center justify-between cursor-pointer hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center space-x-2">
          {isVerified ? (
            <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
          ) : (
            <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400" />
          )}
          <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
            Proof of Work: {(record.tool_name || record.provider || 'Workflow Execution').replace(/_/g, ' ')}
          </span>
          <span
            className={`px-1.5 py-0.5 rounded text-[10px] font-bold uppercase ${
              isVerified
                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-400 dark:border-emerald-900/50'
                : 'bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-950/40 dark:text-amber-400 dark:border-amber-900/50'
            }`}
          >
            {record.status}
          </span>
        </div>

        <div className="flex items-center space-x-2 text-[11px] text-[#475569] dark:text-[#B1BDCA]">
          <span className="font-mono text-[10px]">{record.action_id}</span>
          {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
        </div>
      </div>

      {/* Expanded Verification Details */}
      {expanded && (
        <div className="p-3.5 border-t border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] space-y-3">
          {record.summary && (
            <p className="text-[11.5px] text-[#475569] dark:text-[#B1BDCA] leading-relaxed">
              {record.summary}
            </p>
          )}

          {/* Planned vs Executed Steps */}
          {record.executed_steps && record.executed_steps.length > 0 && (
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#8C959F] dark:text-[#8392A4] mb-1.5">
                Executed Steps
              </div>
              <div className="space-y-1">
                {record.executed_steps.map((st, idx) => (
                  <div key={idx} className="flex items-center space-x-1.5 text-[11px] text-[#0D1117] dark:text-[#B1BDCA]">
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                    <span>{st}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Ground-Truth Evidence Block */}
          {record.evidence && Object.keys(record.evidence).length > 0 && (
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#8C959F] dark:text-[#8392A4] mb-1.5 flex items-center space-x-1">
                <Hash className="w-3 h-3" />
                <span>Verified Evidence (Sanitized)</span>
              </div>
              <div className="p-2.5 rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] font-mono text-[10.5px] text-[#0D1117] dark:text-[#B1BDCA] whitespace-pre-wrap leading-relaxed overflow-x-auto">
                {JSON.stringify(record.evidence, null, 2)}
              </div>
            </div>
          )}

          {/* Generated Artifacts */}
          {record.artifacts && record.artifacts.length > 0 && (
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#8C959F] dark:text-[#8392A4] mb-1.5 flex items-center space-x-1">
                <FileText className="w-3 h-3" />
                <span>Verified Artifacts</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {record.artifacts.map((art, idx) => (
                  <div
                    key={idx}
                    className="px-2.5 py-1 rounded-md bg-[#F8FAFC] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[11px] font-mono flex items-center space-x-1"
                  >
                    <span>{art.name || art.path || 'Artifact'}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Verification Timestamp */}
          <div className="pt-2 flex items-center justify-between text-[10px] text-[#8C959F] dark:text-[#8392A4] border-t border-[#F4F4F2] dark:border-[#354252]">
            <div className="flex items-center space-x-1">
              <Clock className="w-3 h-3" />
              <span>Verified at {new Date(record.created_at || (record as any).verified_at || Date.now()).toLocaleTimeString()}</span>
            </div>
            <span>Provider: {record.provider || 'omniact'}</span>
          </div>
        </div>
      )}
    </div>
  );
};
