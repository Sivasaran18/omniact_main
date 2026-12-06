import React, { useEffect, useState, useRef } from 'react';
import {
  Download,
  Eye,
  Folder,
  RefreshCw,
  Search,
  UploadCloud,
  FileText,
  Presentation,
  FileSpreadsheet,
  Database,
  Image as ImageIcon,
  Loader2,
  CheckCircle2,
} from 'lucide-react';
import { api } from '../../api/client';
import { WorkspaceFile } from '../../types';
import { useApp } from '../../context/AppContext';

export const FilesView: React.FC = () => {
  const { openFilePreview } = useApp();
  const [files, setFiles] = useState<WorkspaceFile[]>([]);
  const [loading, setLoading] = useState(false);
  const [filter, setFilter] = useState<'all' | 'pdf' | 'pptx' | 'xlsx' | 'csv' | 'docx' | 'markdown' | 'images'>('all');
  const [search, setSearch] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchFiles = async () => {
    setLoading(true);
    try {
      const res = await api.getFiles();
      setFiles(res.files || []);
    } catch (err) {
      console.error('Failed to fetch workspace files:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFiles();
  }, []);

  const handleFileUpload = async (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;
    setIsUploading(true);
    setUploadError(null);
    setUploadSuccess(null);
    try {
      const filesArray = Array.from(fileList);
      const res = await api.uploadFiles(filesArray);
      setUploadSuccess(`Successfully uploaded & indexed ${res.count} file(s).`);
      await fetchFiles();
      setTimeout(() => setUploadSuccess(null), 4000);
    } catch (err: any) {
      setUploadError(err.message || 'File upload failed');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const filteredFiles = files.filter(f => {
    const ext = f.extension.toLowerCase();
    const isImage = ['.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg'].includes(ext);

    const matchesFilter =
      filter === 'all' ||
      (filter === 'pdf' && (f.is_pdf || ext === '.pdf')) ||
      (filter === 'pptx' && (f.is_pptx || ext === '.pptx')) ||
      (filter === 'xlsx' && (f.is_xlsx || ['.xlsx', '.xls'].includes(ext))) ||
      (filter === 'csv' && (f.is_csv || ['.csv', '.tsv'].includes(ext))) ||
      (filter === 'docx' && (f.is_docx || ext === '.docx')) ||
      (filter === 'markdown' && (f.is_markdown || ['.md', '.markdown'].includes(ext))) ||
      (filter === 'images' && (f.is_image || isImage));

    const matchesSearch =
      f.name.toLowerCase().includes(search.toLowerCase()) ||
      f.relative_path.toLowerCase().includes(search.toLowerCase());

    return matchesFilter && matchesSearch;
  });

  const getBadgeConfig = (file: WorkspaceFile) => {
    const ext = file.extension.toLowerCase();
    if (file.is_pdf || ext === '.pdf') {
      return {
        label: 'PDF',
        color: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/10 dark:text-rose-400 dark:border-rose-500/20',
        icon: <FileText className="w-3.5 h-3.5" />,
      };
    }
    if (file.is_pptx || ext === '.pptx') {
      return {
        label: 'PPTX SLIDES',
        color: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/10 dark:text-amber-400 dark:border-amber-500/20',
        icon: <Presentation className="w-3.5 h-3.5" />,
      };
    }
    if (file.is_xlsx || ['.xlsx', '.xls'].includes(ext)) {
      return {
        label: 'EXCEL SHEET',
        color: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-400 dark:border-emerald-500/20',
        icon: <FileSpreadsheet className="w-3.5 h-3.5" />,
      };
    }
    if (file.is_csv || ['.csv', '.tsv'].includes(ext)) {
      return {
        label: 'CSV DATASET',
        color: 'bg-teal-50 text-teal-700 border-teal-200 dark:bg-teal-500/10 dark:text-teal-400 dark:border-teal-500/20',
        icon: <Database className="w-3.5 h-3.5" />,
      };
    }
    if (file.is_docx || ext === '.docx') {
      return {
        label: 'WORD DOCX',
        color: 'bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-500/10 dark:text-blue-400 dark:border-blue-500/20',
        icon: <FileText className="w-3.5 h-3.5" />,
      };
    }
    if (file.is_image || ['.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg'].includes(ext)) {
      return {
        label: 'IMAGE',
        color: 'bg-purple-50 text-purple-700 border-purple-200 dark:bg-purple-500/10 dark:text-purple-400 dark:border-purple-500/20',
        icon: <ImageIcon className="w-3.5 h-3.5" />,
      };
    }
    return {
      label: ext.replace('.', '').toUpperCase() || 'FILE',
      color: 'bg-[#F1F5F9] text-[#475569] border-[#E2E8F0] dark:bg-zinc-800 dark:text-[#B1BDCA] dark:border-zinc-700',
      icon: <FileText className="w-3.5 h-3.5" />,
    };
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Top action toolbar */}
      <div className="px-6 py-3.5 border-b border-[#E2E8F0] dark:border-[#354252] flex flex-col md:flex-row items-start md:items-center justify-between gap-3 bg-white dark:bg-[#242D38]">
        {/* Filters */}
        <div className="flex items-center space-x-1 bg-[#F1F5F9] dark:bg-[#2E3A48] p-1 rounded-xl border border-[#E2E8F0] dark:border-[#354252] text-xs overflow-x-auto max-w-full">
          {(
            [
              { id: 'all', label: 'All Files' },
              { id: 'pdf', label: 'PDF' },
              { id: 'pptx', label: 'PowerPoint' },
              { id: 'xlsx', label: 'Excel' },
              { id: 'csv', label: 'CSV' },
              { id: 'docx', label: 'Word' },
              { id: 'markdown', label: 'Markdown' },
              { id: 'images', label: 'Images' },
            ] as const
          ).map(tab => (
            <button
              key={tab.id}
              onClick={() => setFilter(tab.id)}
              className={`px-3 py-1 rounded-lg font-semibold text-[11px] whitespace-nowrap transition-all ${
                filter === tab.id
                  ? 'bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] shadow-2xs'
                  : 'text-[#475569] hover:text-[#0D1117] dark:text-[#B1BDCA] dark:hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Search & Actions */}
        <div className="flex items-center space-x-2.5 w-full md:w-auto">
          <div className="relative flex-1 md:w-60">
            <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-[#8C959F]" />
            <input
              type="text"
              placeholder="Search documents..."
              value={search}
              onChange={e => setSearch(e.target.value)}
              className="w-full text-xs pl-8 pr-3 py-1.5 rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] focus:border-[#2563EB] text-[#0D1117] dark:text-[#F5F7FA] placeholder-[#8A9096] focus:outline-none"
            />
          </div>

          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-[#0D1117] hover:bg-[#1E293B] dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] text-white transition-colors flex-shrink-0 shadow-2xs"
          >
            {isUploading ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <UploadCloud className="w-3.5 h-3.5" />
            )}
            <span>Upload</span>
          </button>

          <button
            onClick={fetchFiles}
            title="Refresh"
            className="p-1.5 rounded-lg text-[#475569] hover:text-[#0D1117] dark:text-[#B1BDCA] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Hidden file input */}
      <input
        type="file"
        ref={fileInputRef}
        multiple
        onChange={e => handleFileUpload(e.target.files)}
        className="hidden"
        accept=".pdf,.docx,.pptx,.xlsx,.xls,.csv,.tsv,.txt,.md,.png,.jpg,.jpeg,.webp"
      />

      {/* Alerts */}
      {uploadSuccess && (
        <div className="mx-6 mt-4 p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-400 text-xs flex items-center space-x-2 animate-in fade-in">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0 text-emerald-600 dark:text-emerald-400" />
          <span>{uploadSuccess}</span>
        </div>
      )}
      {uploadError && (
        <div className="mx-6 mt-4 p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-400 text-xs animate-in fade-in">
          {uploadError}
        </div>
      )}

      {/* Files List / Dropzone */}
      <div className="flex-1 overflow-y-auto p-6">
        <div className="max-w-5xl mx-auto space-y-4">
          {/* Drag & Drop Upload Zone */}
          <div
            onDragOver={e => { e.preventDefault(); setIsDragging(true); }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={e => {
              e.preventDefault();
              setIsDragging(false);
              handleFileUpload(e.dataTransfer.files);
            }}
            onClick={() => fileInputRef.current?.click()}
            className={`border-2 border-dashed rounded-2xl p-6 text-center cursor-pointer transition-all ${
              isDragging
                ? 'border-[#2563EB] bg-blue-50/10'
                : 'border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] hover:border-[#2563EB]/60'
            }`}
          >
            <UploadCloud className="w-8 h-8 text-[#2563EB] dark:text-[#3B82F6] mx-auto mb-2" />
            <p className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
              Drop files here or click to upload
            </p>
            <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] mt-0.5">
              Supports PDF, Word (DOCX), PowerPoint (PPTX), Excel (XLSX), CSV datasets, Text &amp; Images with auto-RAG indexing.
            </p>
          </div>

          {loading ? (
            <div className="text-center py-12 text-xs text-[#8C959F]">Loading verified workspace documents...</div>
          ) : filteredFiles.length === 0 ? (
            <div className="text-center py-16">
              <Folder className="w-10 h-10 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-2" />
              <p className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">No documents match your filter.</p>
              <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] mt-1">Upload a document or ask OMNIACT in chat to generate presentations, reports, or spreadsheets!</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              {filteredFiles.map((file, idx) => {
                const badge = getBadgeConfig(file);
                return (
                  <div
                    key={idx}
                    className="p-4 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] hover:border-[#2563EB]/40 shadow-2xs hover:shadow-card transition-all flex flex-col justify-between"
                  >
                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <span
                          className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-bold tracking-wider border ${badge.color}`}
                        >
                          {badge.icon}
                          <span>{badge.label}</span>
                        </span>
                        <span className="text-[11px] font-mono text-[#8C959F]">{file.size_formatted}</span>
                      </div>
                      <h4 className="text-xs sm:text-sm font-semibold text-[#0D1117] dark:text-[#F5F7FA] truncate mb-1" title={file.name}>
                        {file.name}
                      </h4>
                      <p className="text-[11px] text-[#475569] dark:text-[#B1BDCA] truncate font-mono mb-3">
                        {file.relative_path}
                      </p>
                    </div>

                    <div className="flex items-center justify-between pt-3 border-t border-[#F4F4F2] dark:border-[#354252] text-[11px]">
                      <span className="text-[#8C959F]">{file.mtime_formatted}</span>

                      <div className="flex items-center space-x-1.5">
                        <button
                          onClick={() => openFilePreview(file.relative_path, file.name)}
                          className="flex items-center space-x-1 px-2.5 py-1 rounded-lg text-xs font-semibold text-[#2563EB] dark:text-[#3B82F6] hover:bg-blue-50 dark:hover:bg-blue-950/30 transition-colors"
                        >
                          <Eye className="w-3.5 h-3.5" />
                          <span>Preview</span>
                        </button>
                        <a
                          href={file.download_url}
                          download={file.name}
                          className="flex items-center space-x-1 px-2.5 py-1 rounded-lg text-xs font-semibold text-[#475569] hover:text-[#0D1117] dark:text-[#B1BDCA] dark:hover:text-zinc-100 hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
                        >
                          <Download className="w-3.5 h-3.5" />
                          <span>Download</span>
                        </a>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
