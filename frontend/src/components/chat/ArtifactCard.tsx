import React from 'react';
import {
  Download,
  Eye,
  CheckCircle2,
  FileText,
  Presentation,
  FileSpreadsheet,
  Database,
  Image as ImageIcon,
  ExternalLink,
  FileCode,
} from 'lucide-react';
import { FileArtifact } from '../../types';
import { useApp } from '../../context/AppContext';

export const ArtifactCard: React.FC<{ artifact: FileArtifact }> = ({ artifact }) => {
  const { openFilePreview } = useApp();

  const ext = (artifact.extension || '').toLowerCase().replace(/^\./, '');
  const isGoogleDoc =
    artifact.type === 'gdoc' ||
    ext === 'gdoc' ||
    artifact.download_url?.includes('docs.google.com/document') ||
    artifact.relative_path?.includes('docs.google.com/document');
  const isGoogleSheet =
    artifact.type === 'gsheet' ||
    ext === 'gsheet' ||
    artifact.download_url?.includes('docs.google.com/spreadsheets') ||
    artifact.relative_path?.includes('docs.google.com/spreadsheets');

  const isPdf = ext === 'pdf';
  const isPptx = ['pptx', 'ppt'].includes(ext);
  const isXlsx = ['xlsx', 'xls'].includes(ext);
  const isDocx = ['docx', 'doc'].includes(ext);
  const isCsv = ['csv', 'tsv'].includes(ext);
  const isImage = ['png', 'jpg', 'jpeg', 'webp', 'gif', 'svg'].includes(ext);
  const isCode = ['py', 'json', 'yaml', 'yml', 'html', 'css', 'js', 'ts'].includes(ext);

  // Theme styling configuration
  const getThemeConfig = () => {
    if (isGoogleDoc) {
      return {
        badgeBg: 'bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-400 border-blue-200 dark:border-blue-800/40',
        hoverBorder: 'hover:border-blue-400 dark:hover:border-blue-600',
        label: 'Google Doc',
        icon: <FileText className="w-5 h-5 text-blue-600 dark:text-blue-400" />,
      };
    }
    if (isGoogleSheet) {
      return {
        badgeBg: 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-800/40',
        hoverBorder: 'hover:border-emerald-400 dark:hover:border-emerald-600',
        label: 'Google Sheet',
        icon: <FileSpreadsheet className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />,
      };
    }
    if (isPdf) {
      return {
        badgeBg: 'bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-400 border-rose-200 dark:border-rose-800/40',
        hoverBorder: 'hover:border-rose-400 dark:hover:border-rose-600',
        label: 'PDF Document',
        icon: <FileText className="w-5 h-5 text-rose-600 dark:text-rose-400" />,
      };
    }
    if (isPptx) {
      return {
        badgeBg: 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-400 border-amber-200 dark:border-amber-800/40',
        hoverBorder: 'hover:border-amber-400 dark:hover:border-amber-600',
        label: 'Presentation Deck',
        icon: <Presentation className="w-5 h-5 text-amber-600 dark:text-amber-400" />,
      };
    }
    if (isXlsx) {
      return {
        badgeBg: 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-800/40',
        hoverBorder: 'hover:border-emerald-400 dark:hover:border-emerald-600',
        label: 'Excel Workbook',
        icon: <FileSpreadsheet className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />,
      };
    }
    if (isDocx) {
      return {
        badgeBg: 'bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-400 border-blue-200 dark:border-blue-800/40',
        hoverBorder: 'hover:border-blue-400 dark:hover:border-blue-600',
        label: 'Word Document',
        icon: <FileText className="w-5 h-5 text-blue-600 dark:text-blue-400" />,
      };
    }
    if (isCsv) {
      return {
        badgeBg: 'bg-teal-50 dark:bg-teal-950/40 text-teal-700 dark:text-teal-400 border-teal-200 dark:border-teal-800/40',
        hoverBorder: 'hover:border-teal-400 dark:hover:border-teal-600',
        label: 'Data Sheet',
        icon: <Database className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
      };
    }
    if (isImage) {
      return {
        badgeBg: 'bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-400 border-purple-200 dark:border-purple-800/40',
        hoverBorder: 'hover:border-purple-400 dark:hover:border-purple-600',
        label: 'Image Asset',
        icon: <ImageIcon className="w-5 h-5 text-purple-600 dark:text-purple-400" />,
      };
    }
    if (isCode) {
      return {
        badgeBg: 'bg-slate-50 dark:bg-slate-900/40 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-800/40',
        hoverBorder: 'hover:border-slate-400 dark:hover:border-slate-600',
        label: 'Source Code',
        icon: <FileCode className="w-5 h-5 text-slate-600 dark:text-slate-400" />,
      };
    }
    return {
      badgeBg: 'bg-stone-50 dark:bg-stone-900/40 text-stone-700 dark:text-stone-300 border-stone-200 dark:border-stone-800/40',
      hoverBorder: 'hover:border-stone-400 dark:hover:border-stone-600',
      label: 'Deliverable',
      icon: <FileText className="w-5 h-5 text-stone-600 dark:text-stone-400" />,
    };
  };

  const theme = getThemeConfig();

  const handleOpenPreview = () => {
    openFilePreview(artifact.relative_path, artifact.name);
  };

  return (
    <div
      className={`group relative flex items-center justify-between p-3.5 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] my-2 transition-all duration-200 ${theme.hoverBorder} shadow-2xs hover:shadow-card`}
    >
      {/* Left: Icon & Details */}
      <div className="flex items-center space-x-3.5 min-w-0 flex-1 mr-3">
        {/* Format Icon Box */}
        <div
          className={`w-11 h-11 rounded-xl flex items-center justify-center border transition-transform duration-150 group-hover:scale-105 ${theme.badgeBg} flex-shrink-0 shadow-2xs`}
        >
          {theme.icon}
        </div>

        {/* Metadata Details */}
        <div className="min-w-0 flex-1">
          <div className="flex items-center space-x-2 truncate">
            <span
              className="text-xs sm:text-sm font-semibold text-[#0D1117] dark:text-[#F5F7FA] truncate group-hover:text-[#2563EB] dark:group-hover:text-[#719CF5] transition-colors"
              title={artifact.name}
            >
              {artifact.name}
            </span>
            <span
              title="Verified OMNIACT Deliverable"
              className="inline-flex items-center text-emerald-600 dark:text-emerald-400 flex-shrink-0"
            >
              <CheckCircle2 className="w-3.5 h-3.5" />
            </span>
          </div>

          <div className="flex items-center space-x-2 text-[11px] text-[#475569] dark:text-[#8392A4] font-mono mt-0.5">
            <span className="font-semibold text-[#0D1117] dark:text-[#B1BDCA] uppercase tracking-wider text-[10px] px-1.5 py-0.2 rounded bg-black/5 dark:bg-white/5">
              {ext.toUpperCase() || 'FILE'}
            </span>
            <span>•</span>
            <span>{theme.label}</span>
            {artifact.size_formatted && (
              <>
                <span>•</span>
                <span>{artifact.size_formatted}</span>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Right: Actions */}
      <div className="flex items-center space-x-2 flex-shrink-0">
        {/* Preview Button */}
        <button
          onClick={handleOpenPreview}
          title="Open interactive preview"
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-[#F1F5F9] dark:bg-[#1B222B] text-[#0D1117] dark:text-[#F5F7FA] hover:bg-[#E2E8F0] dark:hover:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] transition-all hover:scale-[1.02] active:scale-[0.98]"
        >
          <Eye className="w-3.5 h-3.5 text-[#475569] dark:text-[#8392A4]" />
          <span>Preview</span>
        </button>

        {/* External Link Button (Google Docs / Sheets) or Direct Download */}
        {isGoogleDoc || isGoogleSheet ? (
          <a
            href={artifact.download_url || artifact.relative_path}
            target="_blank"
            rel="noopener noreferrer"
            title={isGoogleDoc ? 'Open in Google Docs' : 'Open in Google Sheets'}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-[#2563EB] hover:bg-[#1D4ED8] dark:bg-[#719CF5] dark:hover:bg-[#5889F3] text-white dark:text-[#101419] transition-all shadow-2xs hover:scale-[1.02] active:scale-[0.98]"
          >
            <span>Open in {isGoogleDoc ? 'Docs' : 'Sheets'}</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        ) : (
          <a
            href={artifact.download_url}
            download={artifact.name}
            title="Download file to computer"
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-[#2563EB] hover:bg-[#1D4ED8] dark:bg-[#719CF5] dark:hover:bg-[#5889F3] text-white dark:text-[#101419] transition-all shadow-2xs hover:scale-[1.02] active:scale-[0.98]"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Download</span>
          </a>
        )}
      </div>
    </div>
  );
};
