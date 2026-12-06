import React, { useState } from 'react';
import {
  Table,
  Calendar,
  DollarSign,
  FileSpreadsheet,
  FileText,
  TrendingUp,
  TrendingDown,
} from 'lucide-react';
import { api } from '../../api/client';

interface InteractiveOutputProps {
  type: string;
  data: Record<string, any>;
}

export const InteractiveOutputRenderer: React.FC<InteractiveOutputProps> = ({ type, data }) => {
  const [tableFilter, setTableFilter] = useState('');
  const [sortCol, setSortCol] = useState<number | null>(null);
  const [sortAsc, setSortAsc] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [exportFeedback, setExportFeedback] = useState<string | null>(null);

  const handleExportXlsx = async () => {
    setExporting(true);
    setExportFeedback(null);
    try {
      const res = await api.exportInteractiveXlsx(type, data);
      if (res.ok) {
        setExportFeedback(`Exported to ${res.file_name || 'Excel'}`);
        setTimeout(() => setExportFeedback(null), 4000);
      }
    } catch (err: any) {
      setExportFeedback(`Export failed: ${err.message}`);
    } finally {
      setExporting(false);
    }
  };

  const handleExportPdf = async () => {
    setExporting(true);
    setExportFeedback(null);
    try {
      const res = await api.exportInteractivePdf(type, data);
      if (res.ok) {
        setExportFeedback(`Exported to ${res.file_name || 'PDF'}`);
        setTimeout(() => setExportFeedback(null), 4000);
      }
    } catch (err: any) {
      setExportFeedback(`Export failed: ${err.message}`);
    } finally {
      setExporting(false);
    }
  };

  // 1. EDITABLE TABLE
  if (type === 'editable_table' || data.headers) {
    const headers: string[] = data.headers || [];
    let rows: any[][] = data.rows || [];

    if (tableFilter.trim()) {
      rows = rows.filter(r => r.some(cell => String(cell).toLowerCase().includes(tableFilter.toLowerCase())));
    }

    if (sortCol !== null) {
      rows = [...rows].sort((a, b) => {
        const valA = a[sortCol];
        const valB = b[sortCol];
        if (typeof valA === 'number' && typeof valB === 'number') {
          return sortAsc ? valA - valB : valB - valA;
        }
        return sortAsc ? String(valA).localeCompare(String(valB)) : String(valB).localeCompare(String(valA));
      });
    }

    return (
      <div className="my-3 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] shadow-subtle overflow-hidden text-xs">
        {/* Table Header toolbar */}
        <div className="px-4 py-3 border-b border-[#E2E8F0] dark:border-[#354252] flex flex-wrap items-center justify-between gap-2 bg-[#F8FAFC] dark:bg-[#242D38]">
          <div className="flex items-center space-x-2">
            <Table className="w-4 h-4 text-[#2563EB] dark:text-[#3B82F6]" />
            <h4 className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">{data.title || 'Interactive Table'}</h4>
            <span className="text-[10.5px] text-[#475569] dark:text-[#B1BDCA]">({rows.length} rows)</span>
          </div>

          <div className="flex items-center space-x-2">
            <input
              type="text"
              placeholder="Filter table..."
              value={tableFilter}
              onChange={e => setTableFilter(e.target.value)}
              className="px-2.5 py-1 text-xs rounded-lg border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-none focus:border-[#2563EB]"
            />
            <button
              onClick={handleExportXlsx}
              disabled={exporting}
              className="px-2.5 py-1 rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] border border-[#E2E8F0] dark:border-[#354252] hover:bg-[#F1F5F9] flex items-center space-x-1 font-medium transition"
            >
              <FileSpreadsheet className="w-3 h-3 text-emerald-600 dark:text-emerald-400" />
              <span>XLSX</span>
            </button>
            <button
              onClick={handleExportPdf}
              disabled={exporting}
              className="px-2.5 py-1 rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#0D1117] dark:text-[#F5F7FA] border border-[#E2E8F0] dark:border-[#354252] hover:bg-[#F1F5F9] flex items-center space-x-1 font-medium transition"
            >
              <FileText className="w-3 h-3 text-rose-600 dark:text-rose-400" />
              <span>PDF</span>
            </button>
          </div>
        </div>

        {exportFeedback && (
          <div className="px-4 py-1.5 bg-emerald-50 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-400 text-[11px] font-medium border-b border-emerald-200 dark:border-emerald-900/50">
            {exportFeedback}
          </div>
        )}

        {/* Scrollable Table Content */}
        <div className="overflow-x-auto max-h-72">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#242D38]">
                {headers.map((h, idx) => (
                  <th
                    key={idx}
                    onClick={() => {
                      if (sortCol === idx) {
                        setSortAsc(!sortAsc);
                      } else {
                        setSortCol(idx);
                        setSortAsc(true);
                      }
                    }}
                    className="p-2.5 font-semibold text-[#475569] dark:text-[#B1BDCA] cursor-pointer hover:bg-[#F1F5F9] dark:hover:bg-[#1E212B] select-none"
                  >
                    <div className="flex items-center space-x-1">
                      <span>{h}</span>
                      {sortCol === idx && <span className="text-[10px]">{sortAsc ? '▲' : '▼'}</span>}
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F4F4F2] dark:divide-[#1E212B]">
              {rows.map((row, rIdx) => (
                <tr key={rIdx} className="hover:bg-[#F8FAFC] dark:hover:bg-[#181A22]/50">
                  {row.map((cell, cIdx) => (
                    <td key={cIdx} className="p-2.5 font-mono text-[11px] text-[#0D1117] dark:text-[#B1BDCA]">
                      {String(cell)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  // 2. FINANCIAL SUMMARY
  if (type === 'financial_summary' || data.metrics) {
    const metrics: any[] = data.metrics || [];
    const currency = data.currency || '$';

    return (
      <div className="my-3 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] shadow-subtle p-4 text-xs space-y-3">
        <div className="flex items-center justify-between border-b border-[#E2E8F0] dark:border-[#354252] pb-2.5">
          <div className="flex items-center space-x-2">
            <DollarSign className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
            <h4 className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">{data.title || 'Financial Summary'}</h4>
            <span className="text-[10.5px] text-[#475569] dark:text-[#B1BDCA]">({data.period || 'Quarterly'})</span>
          </div>

          <div className="flex items-center space-x-1.5">
            <button
              onClick={handleExportXlsx}
              disabled={exporting}
              className="px-2.5 py-1 rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] text-[11px] flex items-center space-x-1 border border-[#E2E8F0] dark:border-[#354252] font-medium"
            >
              <FileSpreadsheet className="w-3 h-3 text-emerald-600 dark:text-emerald-400" />
              <span>Export</span>
            </button>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
          {metrics.map((m, idx) => (
            <div key={idx} className="p-3 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252]">
              <div className="text-[10.5px] text-[#475569] dark:text-[#B1BDCA] font-medium truncate">{m.name}</div>
              <div className="text-base font-bold font-mono text-[#0D1117] dark:text-[#F5F7FA] mt-1">
                {currency}{m.value}
              </div>
              {m.variance_pct !== undefined && (
                <div
                  className={`flex items-center space-x-1 text-[10.5px] font-medium mt-1 ${
                    m.trend === 'up' ? 'text-emerald-600 dark:text-emerald-400' : m.trend === 'down' ? 'text-rose-600 dark:text-rose-400' : 'text-[#475569]'
                  }`}
                >
                  {m.trend === 'up' ? <TrendingUp className="w-3 h-3" /> : m.trend === 'down' ? <TrendingDown className="w-3 h-3" /> : null}
                  <span>{m.variance_pct > 0 ? `+${m.variance_pct}%` : `${m.variance_pct}%`} vs target</span>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    );
  }

  // 3. PROJECT TIMELINE
  if (type === 'project_timeline' || data.stages) {
    const stages: any[] = data.stages || [];
    return (
      <div className="my-3 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] shadow-subtle p-4 text-xs space-y-3">
        <div className="flex items-center space-x-2 border-b border-[#E2E8F0] dark:border-[#354252] pb-2.5">
          <Calendar className="w-4 h-4 text-[#2563EB] dark:text-[#3B82F6]" />
          <h4 className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">{data.title || 'Project Timeline'}</h4>
        </div>

        <div className="relative pl-4 border-l-2 border-[#E2E8F0] dark:border-[#354252] space-y-4">
          {stages.map((st, idx) => (
            <div key={idx} className="relative">
              <span
                className={`absolute -left-[21px] top-1 w-2.5 h-2.5 rounded-full ring-4 ring-white dark:ring-[#14161B] ${
                  st.status === 'completed'
                    ? 'bg-emerald-500'
                    : st.status === 'in_progress'
                    ? 'bg-[#2563EB] animate-pulse'
                    : 'bg-[#D1D5DB] dark:bg-zinc-700'
                }`}
              />
              <div className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">{st.title}</div>
              <div className="text-[10.5px] text-[#475569] dark:text-[#B1BDCA] font-mono">{st.date}</div>
              {st.description && <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] mt-0.5">{st.description}</p>}
            </div>
          ))}
        </div>
      </div>
    );
  }

  return null;
};
