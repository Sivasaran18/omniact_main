import React, { useEffect, useState, useMemo, useRef } from 'react';
import {
  X,
  Download,
  FileText,
  Loader2,
  Presentation,
  FileSpreadsheet,
  Database,
  Image as ImageIcon,
  ChevronLeft,
  ChevronRight,
  Maximize2,
  Minimize2,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Search,
  ExternalLink,
  CheckCircle2,
  FileCode,
  Layers,
  MessageSquare,
  Sparkles,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { api } from '../../api/client';
import { DocumentPreviewData } from '../../types';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { parseDocxFromUrl, ParsedDocx } from '../../utils/docxParser';

export const DocumentPreviewModal: React.FC = () => {
  const { filePreview, closeFilePreview } = useApp();
  const [data, setData] = useState<DocumentPreviewData | null>(null);
  const [docxData, setDocxData] = useState<ParsedDocx | null>(null);
  const [activeSlide, setActiveSlide] = useState(0);
  const [activeSheetIndex, setActiveSheetIndex] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Viewport & Interactive controls
  const [zoom, setZoom] = useState(100);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [fitMode, setFitMode] = useState<'normal' | 'fit-width'>('normal');
  const [searchFilter, setSearchFilter] = useState('');
  const [showPresenterNotes, setShowPresenterNotes] = useState(false);

  const containerRef = useRef<HTMLDivElement>(null);

  const filePath = filePreview.path || '';
  const ext = filePath.toLowerCase().split('.').pop() || '';

  // Detection
  const isGoogleDoc = filePath.includes('docs.google.com/document');
  const isGoogleSheet = filePath.includes('docs.google.com/spreadsheets');
  const isExternalUrl = filePath.startsWith('http://') || filePath.startsWith('https://');

  const isPdf = ext === 'pdf';
  const isPptx = ['pptx', 'ppt'].includes(ext);
  const isXlsx = ['xlsx', 'xls'].includes(ext);
  const isDocx = ['docx', 'doc'].includes(ext);
  const isCsv = ['csv', 'tsv'].includes(ext);
  const isImage = ['png', 'jpg', 'jpeg', 'webp', 'gif', 'svg'].includes(ext);
  const isMarkdown = ['md', 'markdown'].includes(ext);
  const isCode = ['py', 'json', 'yaml', 'yml', 'html', 'css', 'js', 'ts'].includes(ext);

  const downloadUrl = isExternalUrl
    ? filePath
    : `/api/files/download?path=${encodeURIComponent(filePath)}`;

  // Keyboard navigation & Shortcuts (ESC to close, Left/Right for slides)
  useEffect(() => {
    if (!filePreview.isOpen) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        closeFilePreview();
      } else if (isPptx && data?.slides && data.slides.length > 0) {
        if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
          e.preventDefault();
          setActiveSlide(prev => Math.max(0, prev - 1));
        } else if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === ' ') {
          e.preventDefault();
          setActiveSlide(prev => Math.min(data.slides!.length - 1, prev + 1));
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [filePreview.isOpen, isPptx, data?.slides, closeFilePreview]);

  // Load preview data
  useEffect(() => {
    if (!filePreview.isOpen) return;

    // Reset view state
    setZoom(100);
    setFitMode('normal');
    setSearchFilter('');
    setShowPresenterNotes(false);
    setActiveSlide(0);
    setActiveSheetIndex(0);
    setData(null);
    setDocxData(null);
    setError(null);

    // If external Google doc/sheet or PDF/Image, we don't query /api/files/preview
    if (isExternalUrl || isPdf || isImage) {
      setLoading(false);
      return;
    }

    setLoading(true);

    // If DOCX, simultaneously fetch API and client-side binary parser for maximum fidelity
    if (isDocx) {
      const fetchApi = api.previewFile(filePath).catch(() => null);
      const fetchBinary = parseDocxFromUrl(downloadUrl).catch(() => null);

      Promise.all([fetchApi, fetchBinary])
        .then(([apiRes, binaryRes]) => {
          if (binaryRes) {
            setDocxData(binaryRes);
          }
          if (apiRes) {
            setData(apiRes);
          } else if (!binaryRes) {
            setError('Could not parse Word document content.');
          }
        })
        .catch(err => {
          setError(err.message || 'Failed to load preview');
        })
        .finally(() => setLoading(false));
      return;
    }

    // Default: fetch structured preview from API
    api.previewFile(filePath)
      .then(res => {
        setData(res);
      })
      .catch(err => {
        setError(err.message || 'Failed to load preview');
      })
      .finally(() => setLoading(false));
  }, [filePreview.isOpen, filePath, isPdf, isImage, isDocx, isExternalUrl, downloadUrl]);

  if (!filePreview.isOpen) return null;

  // Zoom handlers
  const handleZoomIn = () => setZoom(prev => Math.min(200, prev + 15));
  const handleZoomOut = () => setZoom(prev => Math.max(50, prev - 15));
  const handleResetZoom = () => setZoom(100);
  const handleToggleFitMode = () => {
    setFitMode(prev => (prev === 'normal' ? 'fit-width' : 'normal'));
    setZoom(100);
  };

  // Header Icon & Title Config
  const getHeaderDetails = () => {
    if (isGoogleDoc) {
      return {
        icon: <FileText className="w-5 h-5 text-blue-600 dark:text-blue-400" />,
        badgeText: 'GOOGLE DOC',
        badgeBg: 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/20',
      };
    }
    if (isGoogleSheet) {
      return {
        icon: <FileSpreadsheet className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />,
        badgeText: 'GOOGLE SHEET',
        badgeBg: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20',
      };
    }
    if (isPdf) {
      return {
        icon: <FileText className="w-5 h-5 text-rose-500" />,
        badgeText: 'PDF DOCUMENT',
        badgeBg: 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20',
      };
    }
    if (isPptx) {
      return {
        icon: <Presentation className="w-5 h-5 text-amber-500" />,
        badgeText: 'POWERPOINT DECK',
        badgeBg: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20',
      };
    }
    if (isXlsx) {
      return {
        icon: <FileSpreadsheet className="w-5 h-5 text-emerald-500" />,
        badgeText: 'EXCEL WORKBOOK',
        badgeBg: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20',
      };
    }
    if (isDocx) {
      return {
        icon: <FileText className="w-5 h-5 text-blue-500" />,
        badgeText: 'WORD DOCUMENT',
        badgeBg: 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/20',
      };
    }
    if (isCsv) {
      return {
        icon: <Database className="w-5 h-5 text-teal-500" />,
        badgeText: 'DATASET',
        badgeBg: 'bg-teal-500/10 text-teal-600 dark:text-teal-400 border-teal-500/20',
      };
    }
    if (isImage) {
      return {
        icon: <ImageIcon className="w-5 h-5 text-purple-500" />,
        badgeText: 'IMAGE',
        badgeBg: 'bg-purple-500/10 text-purple-600 dark:text-purple-400 border-purple-500/20',
      };
    }
    if (isCode) {
      return {
        icon: <FileCode className="w-5 h-5 text-slate-500" />,
        badgeText: 'SOURCE CODE',
        badgeBg: 'bg-slate-500/10 text-slate-600 dark:text-slate-400 border-slate-500/20',
      };
    }
    return {
      icon: <FileText className="w-5 h-5 text-zinc-500" />,
      badgeText: ext.toUpperCase() || 'DOCUMENT',
      badgeBg: 'bg-zinc-500/10 text-zinc-600 dark:text-zinc-400 border-zinc-500/20',
    };
  };

  const headerDetails = getHeaderDetails();

  // Dynamic context metrics (e.g. 6 slides, 2 sheets, etc.)
  const getContextMetric = () => {
    if (isPptx && data?.slides) {
      return `Slide ${activeSlide + 1} of ${data.slides.length}`;
    }
    if (isXlsx && data?.sheets && data.sheets.length > 0) {
      const sheet = data.sheets[activeSheetIndex] || data.sheets[0];
      return `${data.sheets.length} Sheets • ${sheet.total_rows} Rows`;
    }
    if (isDocx) {
      const words = docxData?.wordCount || data?.word_count || 0;
      const paragraphs = docxData?.paragraphCount || (data as any)?.paragraph_count || 0;
      if (words > 0) return `${words.toLocaleString()} Words${paragraphs > 0 ? ` • ${paragraphs} Paragraphs` : ''}`;
      return 'Publication View';
    }
    if (isCsv) {
      const rows = data?.total_rows || data?.row_count || 0;
      const cols = data?.headers?.length || 0;
      return `${rows} Rows • ${cols} Columns`;
    }
    if (isPdf) {
      return 'Multi-Page Document';
    }
    return data?.size_formatted || '';
  };

  const contextMetric = getContextMetric();

  return (
    <div
      className={`fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-4 bg-black/60 backdrop-blur-xs animate-in fade-in duration-150 ${
        isFullscreen ? 'p-0' : ''
      }`}
    >
      <div
        ref={containerRef}
        className={`bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] flex flex-col shadow-2xl overflow-hidden transition-all duration-200 ${
          isFullscreen
            ? 'w-full h-full rounded-none'
            : 'max-w-6xl w-full h-[90vh] rounded-2xl'
        }`}
      >
        {/* TOP TOOLBAR */}
        <div className="px-4 sm:px-6 py-3 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-[#F8FAFC] dark:bg-[#242D38] flex-shrink-0">
          {/* Left: File Identity */}
          <div className="flex items-center space-x-3 min-w-0 mr-4">
            <div className="p-2 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-2xs flex-shrink-0">
              {headerDetails.icon}
            </div>

            <div className="min-w-0">
              <div className="flex items-center space-x-2">
                <h3
                  className="text-xs sm:text-sm font-bold text-[#0D1117] dark:text-[#F5F7FA] truncate"
                  title={filePreview.name}
                >
                  {filePreview.name}
                </h3>
                <span
                  className={`px-2 py-0.5 rounded-full border text-[10px] font-bold uppercase tracking-wider flex-shrink-0 font-mono ${headerDetails.badgeBg}`}
                >
                  {headerDetails.badgeText}
                </span>
                {contextMetric && (
                  <span className="hidden md:inline-flex items-center text-[10.5px] font-mono text-[#6B7280] dark:text-[#B1BDCA] bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] px-2 py-0.5 rounded-md">
                    {contextMetric}
                  </span>
                )}
              </div>
              <p
                className="text-[10.5px] font-mono text-[#6B7280] dark:text-[#B1BDCA] truncate mt-0.5 max-w-md"
                title={filePath}
              >
                {filePath}
              </p>
            </div>
          </div>

          {/* Right: Controls & Actions */}
          <div className="flex items-center space-x-1.5 sm:space-x-2 flex-shrink-0">
            {/* Zoom Controls (PDF, DOCX, Image) */}
            {(isPdf || isDocx || isImage) && (
              <div className="hidden sm:flex items-center space-x-1 px-1.5 py-1 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-2xs mr-1">
                <button
                  onClick={handleZoomOut}
                  title="Zoom Out"
                  className="p-1 rounded-lg text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-[#F3F4F6] hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
                >
                  <ZoomOut className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={handleResetZoom}
                  title="Reset Zoom to 100%"
                  className="px-1.5 text-[11px] font-mono font-medium text-[#0D1117] dark:text-[#F5F7FA] hover:text-blue-600 transition-colors"
                >
                  {zoom}%
                </button>
                <button
                  onClick={handleZoomIn}
                  title="Zoom In"
                  className="p-1 rounded-lg text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-[#F3F4F6] hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
                >
                  <ZoomIn className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={handleToggleFitMode}
                  title={fitMode === 'fit-width' ? 'Normal Width' : 'Fit to Width'}
                  className={`p-1 rounded-lg text-xs font-mono font-semibold transition-colors ${
                    fitMode === 'fit-width'
                      ? 'bg-blue-500/10 text-blue-600 dark:text-blue-400'
                      : 'text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-[#F3F4F6] hover:bg-black/5'
                  }`}
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                </button>
              </div>
            )}

            {/* Fullscreen Toggle */}
            <button
              onClick={() => setIsFullscreen(prev => !prev)}
              title={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen'}
              className="p-2 rounded-xl text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-[#F3F4F6] hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
            >
              {isFullscreen ? (
                <Minimize2 className="w-4 h-4" />
              ) : (
                <Maximize2 className="w-4 h-4" />
              )}
            </button>

            {/* External Link (Google Docs/Sheets) or Download Button */}
            {isGoogleDoc || isGoogleSheet ? (
              <a
                href={filePath}
                target="_blank"
                rel="noopener noreferrer"
                title="Open in Google Workspace"
                className="flex items-center space-x-1.5 px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[#2563EB] hover:bg-[#1D4ED8] text-white transition-all shadow-xs"
              >
                <span>Open in {isGoogleDoc ? 'Google Docs' : 'Google Sheets'}</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            ) : (
              <a
                href={downloadUrl}
                download={filePreview.name}
                title="Download original file"
                className="flex items-center space-x-1.5 px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-black dark:bg-white dark:hover:bg-zinc-100 text-white dark:text-[#0D1117] transition-all shadow-xs"
              >
                <Download className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">Download</span>
              </a>
            )}

            {/* Close Modal Button */}
            <button
              onClick={closeFilePreview}
              title="Close Preview (Esc)"
              data-testid="close-preview-modal"
              aria-label="Close Preview"
              className="p-2 rounded-xl text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-[#F3F4F6] hover:bg-black/5 dark:hover:bg-white/5 transition-colors cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* MODAL MAIN BODY */}
        <div className="flex-1 overflow-hidden bg-[#F8FAFC] dark:bg-[#1B222B] flex flex-col relative">
          {/* Loading Spinner */}
          {loading && (
            <div className="flex-1 flex flex-col items-center justify-center p-8 space-y-3 text-[#6B7280] dark:text-[#B1BDCA] text-xs">
              <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
              <span className="font-medium">Loading high-fidelity document preview...</span>
            </div>
          )}

          {/* Error Message */}
          {!loading && error && (
            <div className="flex-1 flex flex-col items-center justify-center p-8 space-y-4 text-center">
              <div className="p-3 rounded-full bg-rose-500/10 text-rose-600 border border-rose-500/20">
                <X className="w-6 h-6" />
              </div>
              <div>
                <h4 className="text-sm font-semibold text-[#0D1117] dark:text-[#F5F7FA] mb-1">Preview Notice</h4>
                <p className="text-xs text-[#6B7280] dark:text-[#B1BDCA] max-w-md">{error}</p>
              </div>
              <a
                href={downloadUrl}
                download={filePreview.name}
                className="px-4 py-2 rounded-xl text-xs font-semibold bg-[#0D1117] text-white hover:bg-black transition-colors"
              >
                Download File Directly
              </a>
            </div>
          )}

          {/* 1. GOOGLE DOCS & GOOGLE SHEETS LIVE EMBED */}
          {!loading && !error && (isGoogleDoc || isGoogleSheet) && (
            <div className="w-full h-full flex flex-col p-3 sm:p-4">
              {/* Google Workspace Banner */}
              <div className="mb-3 p-3.5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <div className={`p-2 rounded-xl ${isGoogleDoc ? 'bg-blue-500/10 text-blue-600' : 'bg-emerald-500/10 text-emerald-600'}`}>
                    {isGoogleDoc ? <FileText className="w-5 h-5" /> : <FileSpreadsheet className="w-5 h-5" />}
                  </div>
                  <div>
                    <h4 className="text-xs sm:text-sm font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
                      Google Workspace {isGoogleDoc ? 'Document' : 'Spreadsheet'}
                    </h4>
                    <p className="text-[11px] text-[#6B7280] dark:text-[#B1BDCA] truncate max-w-lg">
                      Live authenticated preview. For editing or full permissions, open directly in Google Workspace.
                    </p>
                  </div>
                </div>

                <a
                  href={filePath}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-[#2563EB] hover:bg-[#1D4ED8] text-white transition-colors shadow-xs"
                >
                  <span>Open in {isGoogleDoc ? 'Docs' : 'Sheets'}</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>

              {/* Iframe Embed */}
              <div className="flex-1 rounded-2xl overflow-hidden border border-[#E2E8F0] dark:border-[#354252] bg-white shadow-subtle">
                <iframe
                  src={
                    filePath.includes('/edit')
                      ? filePath.replace('/edit', '/preview')
                      : filePath
                  }
                  title={filePreview.name}
                  className="w-full h-full border-0"
                  sandbox="allow-scripts allow-same-origin allow-popups allow-forms"
                />
              </div>
            </div>
          )}

          {/* 2. PDF VIEWER */}
          {!loading && !error && isPdf && (
            <div className="w-full h-full flex flex-col p-2 sm:p-4 overflow-hidden">
              <div
                className="w-full flex-1 rounded-2xl overflow-hidden border border-[#E2E8F0] dark:border-[#354252] bg-white shadow-subtle"
                style={{
                  transform: zoom !== 100 ? `scale(${zoom / 100})` : 'none',
                  transformOrigin: 'top center',
                  transition: 'transform 0.15s ease',
                  width: fitMode === 'fit-width' ? '100%' : undefined,
                }}
              >
                <iframe
                  src={`${downloadUrl}#toolbar=1&navpanes=1&zoom=${zoom}`}
                  title={filePreview.name}
                  className="w-full h-full border-0 bg-white"
                />
              </div>

              {/* PDF Bottom Helper Strip */}
              <div className="mt-2 flex items-center justify-between text-xs text-[#6B7280] dark:text-[#B1BDCA] px-2 flex-shrink-0">
                <span className="text-[11px] font-mono">
                  Multi-page PDF Document • If your browser blocks embedded viewing, use Open in Tab.
                </span>
                <a
                  href={downloadUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center space-x-1 font-semibold text-blue-600 dark:text-blue-400 hover:underline"
                >
                  <ExternalLink className="w-3.5 h-3.5" />
                  <span>Open in Tab</span>
                </a>
              </div>
            </div>
          )}

          {/* 3. IMAGE VIEWER */}
          {!loading && !error && isImage && (
            <div className="w-full h-full flex items-center justify-center p-4 sm:p-6 overflow-auto">
              <div
                className="transition-transform duration-150 flex items-center justify-center max-w-full max-h-full"
                style={{ transform: `scale(${zoom / 100})` }}
              >
                <img
                  src={downloadUrl}
                  alt={filePreview.name}
                  className="max-h-[75vh] max-w-full object-contain rounded-2xl shadow-xl border border-[#E2E8F0] dark:border-[#354252] bg-white"
                />
              </div>
            </div>
          )}

          {/* 4. POWERPOINT (PPTX) STUDIO VIEWER */}
          {!loading && !error && isPptx && data?.slides && data.slides.length > 0 && (
            <div className="w-full h-full flex flex-col md:flex-row overflow-hidden">
              {/* Left Slide Thumbnail Rail */}
              <div className="w-full md:w-64 border-b md:border-b-0 md:border-r border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#242D38] flex flex-col flex-shrink-0">
                <div className="px-4 py-2.5 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between text-xs">
                  <span className="font-bold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-1.5">
                    <Layers className="w-3.5 h-3.5 text-amber-500" />
                    <span>Slide Deck</span>
                  </span>
                  <span className="text-[11px] font-mono text-[#6B7280] dark:text-[#B1BDCA]">
                    {data.slides.length} Slides
                  </span>
                </div>

                <div className="flex-1 overflow-y-auto p-3 space-y-2.5 max-h-40 md:max-h-none flex md:flex-col overflow-x-auto md:overflow-x-hidden space-x-2 md:space-x-0">
                  {data.slides.map((s, idx) => {
                    const isActive = activeSlide === idx;
                    return (
                      <button
                        key={idx}
                        onClick={() => setActiveSlide(idx)}
                        className={`group relative text-left rounded-xl p-2.5 transition-all w-48 md:w-full flex-shrink-0 border ${
                          isActive
                            ? 'bg-amber-500/10 border-amber-500/40 shadow-xs'
                            : 'bg-white dark:bg-[#242D38] border-[#E2E8F0] dark:border-[#354252] hover:border-amber-400/50'
                        }`}
                      >
                        <div className="flex items-center justify-between mb-1.5">
                          <span
                            className={`text-[10px] font-mono font-bold px-1.5 py-0.2 rounded-md ${
                              isActive
                                ? 'bg-amber-500 text-white'
                                : 'bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#6B7280] dark:text-[#B1BDCA]'
                            }`}
                          >
                            Slide {s.slide_number || idx + 1}
                          </span>
                          {s.notes && (
                            <span title="Has presenter notes">
                              <MessageSquare className="w-3 h-3 text-[#9CA3AF]" />
                            </span>
                          )}
                        </div>

                        {/* Mini Thumbnail Silhouette */}
                        <div className="aspect-[16/9] w-full rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] p-2 flex flex-col justify-between overflow-hidden">
                          <p className="text-[10px] font-bold text-[#0D1117] dark:text-[#F5F7FA] line-clamp-1 leading-tight">
                            {s.title || `Slide ${idx + 1}`}
                          </p>
                          <div className="space-y-1 my-1">
                            <div className="w-3/4 h-1 rounded-full bg-amber-500/30" />
                            <div className="w-1/2 h-1 rounded-full bg-black/10 dark:bg-white/10" />
                          </div>
                          <span className="text-[8.5px] text-[#9CA3AF] uppercase font-mono">16:9</span>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Main 16:9 Presentation Canvas */}
              <div className="flex-1 flex flex-col justify-between overflow-y-auto p-4 sm:p-8 bg-[#F1F5F9] dark:bg-[#1B222B]">
                {/* Widescreen Slide Box */}
                <div className="flex-1 flex items-center justify-center">
                  {(() => {
                    const current = data.slides[activeSlide] || data.slides[0];
                    return (
                      <div className="w-full max-w-4xl aspect-[16/9] bg-white dark:bg-[#242D38] rounded-2xl border border-[#E2E8F0] dark:border-[#354252] p-6 sm:p-10 shadow-elevated flex flex-col justify-between relative overflow-hidden">
                        {/* Slide Header */}
                        <div>
                          <div className="flex items-center justify-between mb-4 border-b border-[#E2E8F0] dark:border-[#354252] pb-3">
                            <div className="flex items-center space-x-2">
                              <span className="px-2.5 py-0.5 rounded-full bg-amber-500/10 text-amber-700 dark:text-amber-400 border border-amber-500/20 text-[10.5px] font-bold uppercase tracking-wider font-mono">
                                Slide {current.slide_number}
                              </span>
                              <span className="text-[11px] font-mono text-[#6B7280] dark:text-[#B1BDCA]">OMNIACT Strategic Presentation</span>
                            </div>
                            <span className="text-[10px] font-mono uppercase tracking-wider text-[#9CA3AF]">
                              Widescreen HD (16:9)
                            </span>
                          </div>

                          {/* Slide Title */}
                          <h2 className="text-lg sm:text-2xl font-bold text-[#0D1117] dark:text-[#F5F7FA] tracking-tight mb-6">
                            {current.title}
                          </h2>

                          {/* Bullets & Content */}
                          <ul className="space-y-3.5 my-2">
                            {current.content && current.content.length > 0 ? (
                              current.content.map((pt, pIdx) => (
                                <li key={pIdx} className="flex items-start space-x-3 text-xs sm:text-sm text-[#4B5563] dark:text-[#F5F7FA]">
                                  <span className="w-2 h-2 rounded-full bg-amber-500 mt-1.5 flex-shrink-0 shadow-2xs" />
                                  <span className="leading-relaxed font-normal whitespace-pre-wrap">{pt}</span>
                                </li>
                              ))
                            ) : (
                              <p className="text-xs text-[#9CA3AF] italic">Executive overview slide</p>
                            )}
                          </ul>
                        </div>

                        {/* Slide Footer */}
                        <div className="mt-6 pt-3 border-t border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between text-[11px] text-[#6B7280] dark:text-[#B1BDCA]">
                          <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">OMNIACT AI Autonomous Architecture</span>
                          <span>Slide {activeSlide + 1} of {data.slides.length}</span>
                        </div>
                      </div>
                    );
                  })()}
                </div>

                {/* Presenter Notes Section */}
                {data.slides[activeSlide]?.notes && (
                  <div className="mt-4 max-w-4xl mx-auto w-full">
                    <button
                      onClick={() => setShowPresenterNotes(prev => !prev)}
                      className="flex items-center space-x-2 text-xs font-semibold text-amber-700 dark:text-amber-400 mb-1"
                    >
                      <MessageSquare className="w-3.5 h-3.5" />
                      <span>{showPresenterNotes ? 'Hide Presenter Notes' : 'Show Presenter Notes'}</span>
                    </button>
                    {showPresenterNotes && (
                      <div className="p-3.5 rounded-2xl bg-amber-500/10 border border-amber-500/20 text-xs text-[#4B5563] dark:text-[#F5F7FA] leading-relaxed italic">
                        {data.slides[activeSlide].notes}
                      </div>
                    )}
                  </div>
                )}

                {/* Bottom Navigation Toolbar */}
                <div className="mt-4 flex items-center justify-center space-x-3">
                  <button
                    onClick={() => setActiveSlide(prev => Math.max(0, prev - 1))}
                    disabled={activeSlide === 0}
                    className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] hover:border-amber-400 disabled:opacity-30 disabled:cursor-not-allowed shadow-2xs transition-all"
                  >
                    <ChevronLeft className="w-4 h-4" />
                    <span>Previous</span>
                  </button>

                  <span className="px-3 py-1.5 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs font-mono font-semibold text-[#0D1117] dark:text-[#F5F7FA] shadow-2xs">
                    {activeSlide + 1} / {data.slides.length}
                  </span>

                  <button
                    onClick={() => setActiveSlide(prev => Math.min(data.slides!.length - 1, prev + 1))}
                    disabled={activeSlide === data.slides.length - 1}
                    className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] hover:border-amber-400 disabled:opacity-30 disabled:cursor-not-allowed shadow-2xs transition-all"
                  >
                    <span>Next</span>
                    <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* 5. EXCEL (XLSX) WORKBOOK STUDIO */}
          {!loading && !error && isXlsx && data?.sheets && data.sheets.length > 0 && (
            <div className="w-full h-full flex flex-col bg-white dark:bg-[#242D38] overflow-hidden">
              {/* Sheet Tabs & Search Bar */}
              <div className="px-4 py-2 border-b border-[#E2E8F0] dark:border-[#354252] flex flex-col sm:flex-row sm:items-center justify-between gap-2 bg-[#F8FAFC] dark:bg-[#242D38] flex-shrink-0">
                {/* Worksheet Switcher Tabs */}
                <div className="flex items-center space-x-2 overflow-x-auto pb-1 sm:pb-0">
                  <div className="flex items-center space-x-1.5 mr-2 text-xs font-bold text-emerald-700 dark:text-emerald-400">
                    <FileSpreadsheet className="w-4 h-4" />
                    <span className="hidden md:inline">Sheets:</span>
                  </div>
                  {data.sheets.map((sheet, idx) => {
                    const isActive = activeSheetIndex === idx;
                    return (
                      <button
                        key={idx}
                        onClick={() => {
                          setActiveSheetIndex(idx);
                          setSearchFilter('');
                        }}
                        className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-all border ${
                          isActive
                            ? 'bg-emerald-600 text-white border-emerald-600 shadow-xs'
                            : 'bg-white dark:bg-[#242D38] text-[#6B7280] dark:text-[#B1BDCA] border-[#E2E8F0] dark:border-[#354252] hover:border-emerald-500'
                        }`}
                      >
                        <span>{sheet.sheet_name}</span>
                        <span
                          className={`text-[10px] px-1.5 py-0.2 rounded-full font-mono ${
                            isActive ? 'bg-emerald-700 text-white' : 'bg-black/5 dark:bg-white/5'
                          }`}
                        >
                          {sheet.total_rows}
                        </span>
                      </button>
                    );
                  })}
                </div>

                {/* Instant Table Search Filter */}
                <div className="relative flex-shrink-0">
                  <Search className="w-3.5 h-3.5 text-[#9CA3AF] absolute left-2.5 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    placeholder="Filter spreadsheet rows..."
                    value={searchFilter}
                    onChange={e => setSearchFilter(e.target.value)}
                    className="w-full sm:w-56 pl-8 pr-3 py-1 text-xs rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] placeholder-[#9CA3AF] focus:outline-hidden focus:ring-1 focus:ring-emerald-500"
                  />
                </div>
              </div>

              {/* Spreadsheet Grid Table */}
              <div className="flex-1 overflow-auto p-4 bg-[#F8FAFC] dark:bg-[#1B222B]">
                {(() => {
                  const currentSheet = data.sheets[activeSheetIndex] || data.sheets[0];
                  const headers = currentSheet.headers || [];
                  const rows = currentSheet.sample_rows || [];

                  // Apply filter
                  const filteredRows = searchFilter.trim()
                    ? rows.filter(r =>
                        r.some(cell => String(cell).toLowerCase().includes(searchFilter.toLowerCase()))
                      )
                    : rows;

                  return (
                    <div className="border border-[#E2E8F0] dark:border-[#354252] rounded-2xl overflow-hidden shadow-subtle bg-white dark:bg-[#242D38]">
                      <div className="overflow-x-auto max-h-[calc(90vh-180px)]">
                        <table className="w-full text-xs text-left border-collapse">
                          {/* Frozen Table Headers */}
                          <thead className="sticky top-0 z-10 bg-[#F1F5F9] dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] border-b border-[#E2E8F0] dark:border-[#354252] font-bold shadow-2xs">
                            <tr>
                              {/* Row Number Gutter Header */}
                              <th className="px-3 py-2.5 w-12 text-[#9CA3AF] font-mono text-center border-r border-[#E2E8F0] dark:border-[#354252] bg-[#F1F5F9] dark:bg-[#2E3A48]">
                                #
                              </th>
                              {headers.map((h, i) => (
                                <th
                                  key={i}
                                  className="px-3.5 py-2.5 border-r border-[#E2E8F0] dark:border-[#354252] whitespace-nowrap tracking-wide"
                                >
                                  {h || `Column ${String.fromCharCode(65 + (i % 26))}`}
                                </th>
                              ))}
                            </tr>
                          </thead>

                          {/* Data Rows */}
                          <tbody className="divide-y divide-[#E5E7EB] dark:divide-[#232630]">
                            {filteredRows.map((row, rIdx) => (
                              <tr
                                key={rIdx}
                                className={`transition-colors hover:bg-emerald-500/10 dark:hover:bg-emerald-950/20 ${
                                  rIdx % 2 === 0
                                    ? 'bg-white dark:bg-[#242D38]'
                                    : 'bg-[#F8FAFC] dark:bg-[#242D38]'
                                }`}
                              >
                                {/* Row Number Gutter */}
                                <td className="px-3 py-2 text-[#9CA3AF] font-mono text-center border-r border-[#E2E8F0] dark:border-[#354252] text-[11px] bg-[#F1F5F9] dark:bg-[#2E3A48] font-medium">
                                  {rIdx + 1}
                                </td>
                                {row.map((cell, cIdx) => (
                                  <td
                                    key={cIdx}
                                    className="px-3.5 py-2 border-r border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] font-mono text-[11px] whitespace-nowrap"
                                  >
                                    {cell !== null && cell !== undefined && cell !== '' ? String(cell) : '—'}
                                  </td>
                                ))}
                              </tr>
                            ))}

                            {filteredRows.length === 0 && (
                              <tr>
                                <td
                                  colSpan={headers.length + 1}
                                  className="px-4 py-8 text-center text-xs text-[#9CA3AF] italic"
                                >
                                  No rows matched the search filter "{searchFilter}"
                                </td>
                              </tr>
                            )}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  );
                })()}
              </div>
            </div>
          )}

          {/* 6. WORD (DOCX) PUBLICATION READING VIEW */}
          {!loading && !error && isDocx && (
            <div className="w-full h-full overflow-y-auto p-4 sm:p-8 bg-[#F1F5F9] dark:bg-[#1B222B] flex justify-center">
              {/* Publication Paper Sheet */}
              <div
                className="w-full max-w-3xl bg-white dark:bg-[#242D38] rounded-2xl shadow-elevated border border-[#E2E8F0] dark:border-[#354252] p-6 sm:p-14 my-2 transition-transform duration-150"
                style={{
                  transform: zoom !== 100 ? `scale(${zoom / 100})` : 'none',
                  transformOrigin: 'top center',
                  maxWidth: fitMode === 'fit-width' ? '95%' : undefined,
                }}
              >
                {/* Header Banner */}
                <div className="border-b-2 border-blue-600 pb-6 mb-8">
                  <div className="flex items-center justify-between mb-3">
                    <span className="px-3 py-0.5 rounded-full bg-blue-500/10 text-blue-700 dark:text-blue-300 border border-blue-500/20 text-[11px] font-bold uppercase tracking-wider font-mono">
                      OMNIACT Executive Publication
                    </span>
                    <span className="text-xs font-mono text-[#6B7280] dark:text-[#B1BDCA]">
                      Word Document • {docxData?.wordCount || data?.word_count || 0} Words
                    </span>
                  </div>

                  <h1 className="text-2xl sm:text-3xl font-extrabold text-[#0D1117] dark:text-[#F5F7FA] tracking-tight leading-tight">
                    {docxData?.title || filePreview.name.replace(/\.docx$/i, '').replace(/_/g, ' ')}
                  </h1>

                  {docxData?.subtitle && (
                    <p className="text-sm sm:text-base italic text-[#4B5563] dark:text-[#B1BDCA] mt-2 leading-relaxed">
                      {docxData.subtitle}
                    </p>
                  )}

                  {/* Metadata Grid */}
                  {docxData?.metadata && docxData.metadata.length > 0 && (
                    <div className="mt-5 grid grid-cols-1 sm:grid-cols-2 gap-2 p-3.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs">
                      {docxData.metadata.map((m, mIdx) => (
                        <div key={mIdx} className="flex items-center space-x-2">
                          <span className="font-bold text-[#0D1117] dark:text-[#F5F7FA]">{m.label}:</span>
                          <span className="text-[#6B7280] dark:text-[#B1BDCA] font-mono">{m.value}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Callout Quote Boxes */}
                {docxData?.callouts && docxData.callouts.length > 0 && (
                  <div className="mb-8 space-y-3">
                    {docxData.callouts.map((q, qIdx) => (
                      <div
                        key={qIdx}
                        className="p-4 rounded-xl bg-amber-500/10 border-l-4 border-amber-500 text-xs sm:text-sm text-[#4B5563] dark:text-[#F5F7FA] italic leading-relaxed"
                      >
                        {q}
                      </div>
                    ))}
                  </div>
                )}

                {/* Document Body Sections */}
                {docxData?.sections && docxData.sections.length > 0 ? (
                  <div className="space-y-6">
                    {docxData.sections.map((sec, sIdx) => (
                      <section key={sIdx} className="space-y-3">
                        <h2 className="text-lg sm:text-xl font-bold text-blue-600 dark:text-blue-400 border-b border-[#E2E8F0] dark:border-[#354252] pb-1.5 pt-2">
                          {sec.heading}
                        </h2>
                        {sec.paragraphs.map((p, pIdx) => (
                          <p
                            key={pIdx}
                            className="text-xs sm:text-sm text-[#0D1117] dark:text-[#F5F7FA] leading-relaxed"
                          >
                            {p}
                          </p>
                        ))}
                      </section>
                    ))}
                  </div>
                ) : data?.content ? (
                  <div className="prose-omniact text-xs sm:text-sm text-[#0D1117] dark:text-[#F5F7FA]">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{data.content}</ReactMarkdown>
                  </div>
                ) : (
                  <p className="text-xs text-[#9CA3AF] italic">Publication view loaded.</p>
                )}

                {/* Tables in Document */}
                {docxData?.tables && docxData.tables.length > 0 && (
                  <div className="mt-8 space-y-6">
                    {docxData.tables.map((tbl, tIdx) => (
                      <div key={tIdx} className="border border-[#E2E8F0] dark:border-[#354252] rounded-xl overflow-hidden shadow-2xs">
                        <table className="w-full text-xs text-left">
                          <thead className="bg-[#0D1117] dark:bg-white text-white dark:text-[#0D1117] font-semibold">
                            <tr>
                              {tbl[0]?.map((th, hIdx) => (
                                <th key={hIdx} className="px-3.5 py-2.5 border-r border-[#E2E8F0]/20 last:border-r-0">
                                  {th}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-[#E5E7EB] dark:divide-[#232630]">
                            {tbl.slice(1).map((row, rIdx) => (
                              <tr key={rIdx} className={rIdx % 2 === 0 ? 'bg-white dark:bg-[#242D38]' : 'bg-[#F8FAFC] dark:bg-[#242D38]'}>
                                {row.map((cell, cIdx) => (
                                  <td key={cIdx} className="px-3.5 py-2 border-r border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] font-mono text-[11px] last:border-r-0">
                                    {cell}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    ))}
                  </div>
                )}

                {/* Footer Page Rule */}
                <div className="mt-12 pt-4 border-t border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between text-[11px] text-[#6B7280] dark:text-[#B1BDCA] font-mono">
                  <span>OMNIACT Autonomous Intelligent Assistant</span>
                  <span>Verified Deliverable</span>
                </div>
              </div>
            </div>
          )}

          {/* 7. CSV / DATASET VIEWER */}
          {!loading && !error && isCsv && data?.headers && (
            <div className="w-full h-full flex flex-col bg-white dark:bg-[#242D38] overflow-hidden">
              <div className="px-4 py-2.5 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between bg-[#F8FAFC] dark:bg-[#242D38] text-xs">
                <div className="flex items-center space-x-2">
                  <Database className="w-4 h-4 text-teal-600" />
                  <span className="font-semibold text-teal-600 dark:text-teal-400">CSV Dataset</span>
                  <span className="text-[#9CA3AF]">•</span>
                  <span className="text-[#6B7280] dark:text-[#B1BDCA]">
                    {data.total_rows || data.row_count || 0} Records, {data.headers.length} Columns
                  </span>
                </div>

                <div className="relative">
                  <Search className="w-3.5 h-3.5 text-[#9CA3AF] absolute left-2.5 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    placeholder="Search records..."
                    value={searchFilter}
                    onChange={e => setSearchFilter(e.target.value)}
                    className="w-48 pl-8 pr-3 py-1 text-xs rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-teal-500"
                  />
                </div>
              </div>

              <div className="flex-1 overflow-auto p-4 bg-[#F8FAFC] dark:bg-[#1B222B]">
                {(() => {
                  const headers = data.headers || [];
                  const rows = data.sample_rows || [];
                  const filtered = searchFilter.trim()
                    ? rows.filter(r =>
                        r.some(cell => String(cell).toLowerCase().includes(searchFilter.toLowerCase()))
                      )
                    : rows;

                  return (
                    <div className="border border-[#E2E8F0] dark:border-[#354252] rounded-2xl overflow-hidden shadow-subtle bg-white dark:bg-[#242D38]">
                      <table className="w-full text-xs text-left border-collapse">
                        <thead className="bg-[#F1F5F9] dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] border-b border-[#E2E8F0] dark:border-[#354252] font-semibold sticky top-0 z-10 shadow-2xs">
                          <tr>
                            <th className="px-3 py-2.5 w-12 text-[#9CA3AF] font-mono text-center border-r border-[#E2E8F0] dark:border-[#354252] bg-[#F1F5F9] dark:bg-[#2E3A48]">
                              #
                            </th>
                            {headers.map((h, i) => (
                              <th key={i} className="px-3.5 py-2.5 border-r border-[#E2E8F0] dark:border-[#354252] whitespace-nowrap">
                                {h}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#E5E7EB] dark:divide-[#232630]">
                          {filtered.map((row, rIdx) => (
                            <tr
                              key={rIdx}
                              className={
                                rIdx % 2 === 0
                                  ? 'bg-white dark:bg-[#242D38]'
                                  : 'bg-[#F8FAFC] dark:bg-[#242D38]'
                              }
                            >
                              <td className="px-3 py-2 text-[#9CA3AF] font-mono text-center border-r border-[#E2E8F0] dark:border-[#354252] text-[11px]">
                                {rIdx + 1}
                              </td>
                              {row.map((cell, cIdx) => (
                                <td
                                  key={cIdx}
                                  className="px-3.5 py-2 border-r border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] font-mono text-[11px] whitespace-nowrap"
                                >
                                  {cell !== null && cell !== undefined ? String(cell) : '—'}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  );
                })()}
              </div>
            </div>
          )}

          {/* 8. MARKDOWN / TEXT / CODE VIEWER */}
          {!loading && !error && !isGoogleDoc && !isGoogleSheet && !isPdf && !isImage && !isPptx && !isXlsx && !isDocx && !isCsv && (
            <div className="w-full h-full overflow-y-auto p-4 sm:p-8 bg-white dark:bg-[#242D38]">
              <div className="max-w-3xl mx-auto">
                {isMarkdown ? (
                  <div className="prose-omniact text-xs sm:text-sm text-[#0D1117] dark:text-[#F5F7FA]">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {data?.content || 'No markdown content available.'}
                    </ReactMarkdown>
                  </div>
                ) : (
                  <pre className="font-mono text-xs text-[#0D1117] dark:text-[#F5F7FA] whitespace-pre-wrap leading-relaxed p-4 rounded-2xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252]">
                    {data?.content || data?.message || 'No text content available.'}
                  </pre>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
