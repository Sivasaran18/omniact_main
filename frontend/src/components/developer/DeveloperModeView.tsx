import React, { useState, useEffect } from 'react';
import {
  Code2,
  FolderTree,
  Search,
  Play,
  GitPullRequest,
  FileCode,
  CheckCircle2,
  XCircle,
  AlertCircle,
  RefreshCw,
  Terminal,
  ChevronRight,
  ChevronDown,
  Layers,
  ArrowRight,
  ShieldCheck,
  FileCheck
} from 'lucide-react';
import { api } from '../../api/client';

export const DeveloperModeView: React.FC = () => {
  const defaultPath = '.';

  const [activeTab, setActiveTab] = useState<'explorer' | 'search' | 'patch' | 'tests' | 'pr'>('explorer');
  const [repoPath, setRepoPath] = useState<string>(defaultPath);

  // Explorer State
  const [treeData, setTreeData] = useState<any>(null);
  const [treeLoading, setTreeLoading] = useState(false);
  const [maxDepth, setMaxDepth] = useState(3);

  // Search State
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [extensionsFilter, setExtensionsFilter] = useState('');

  // Patch Proposal State
  const [patchFilePath, setPatchFilePath] = useState('');
  const [patchContent, setPatchContent] = useState('');
  const [patchSummary, setPatchSummary] = useState('');
  const [patchProposal, setPatchProposal] = useState<any>(null);
  const [patchLoading, setPatchLoading] = useState(false);

  // Test Runner State
  const [testFramework, setTestFramework] = useState<'python -m unittest discover tests' | 'pytest' | 'npm test'>('python -m unittest discover tests');
  const [customTestCmd, setCustomTestCmd] = useState('');
  const [testResult, setTestResult] = useState<any>(null);
  const [testLoading, setTestLoading] = useState(false);

  // PR Staging State
  const [prTitle, setPrTitle] = useState('');
  const [prBody, setPrBody] = useState('');
  const [prBranch, setPrBranch] = useState('');
  const [prResult, setPrResult] = useState<any>(null);
  const [prLoading, setPrLoading] = useState(false);

  // Inline Notification State
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  // Load tree initially
  const handleInspect = async (overridePath?: string, overrideDepth?: number) => {
    const targetPath = overridePath || repoPath;
    const targetDepth = overrideDepth !== undefined ? overrideDepth : maxDepth;
    setTreeLoading(true);
    setErrorBanner(null);
    try {
      const res = await api.devInspect(targetPath, targetDepth);
      if (res && res.structure) {
        setTreeData(res);
      }
    } catch (err: any) {
      setErrorBanner(`Failed to inspect repository: ${err.message}`);
    } finally {
      setTreeLoading(false);
    }
  };

  useEffect(() => {
    handleInspect(repoPath, maxDepth);
  }, [repoPath]);

  // Code search
  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setSearchLoading(true);
    setErrorBanner(null);
    try {
      const extList = extensionsFilter
        ? extensionsFilter.split(',').map(s => s.trim().replace(/^\./, ''))
        : undefined;
      const res = await api.devSearch(repoPath, searchQuery.trim(), extList);
      if (res && res.matches) {
        setSearchResults(res.matches);
      } else {
        setSearchResults([]);
      }
    } catch (err: any) {
      setErrorBanner(`Search error: ${err.message}`);
    } finally {
      setSearchLoading(false);
    }
  };

  // Propose patch
  const handleProposePatch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patchFilePath.trim() || !patchContent) return;
    setPatchLoading(true);
    setErrorBanner(null);
    try {
      const res = await api.devProposePatch(patchFilePath.trim(), patchContent, patchSummary || 'Proposed code update');
      setPatchProposal(res);
    } catch (err: any) {
      setErrorBanner(`Patch error: ${err.message}`);
    } finally {
      setPatchLoading(false);
    }
  };

  // Run test suite
  const handleRunTests = async () => {
    setTestLoading(true);
    setTestResult(null);
    setErrorBanner(null);
    try {
      const cmd = customTestCmd.trim() || testFramework;
      const res = await api.devRunTests(repoPath, cmd, 45);
      setTestResult(res);
    } catch (err: any) {
      setTestResult({
        ok: false,
        passed: false,
        error: err.message,
        stdout: '',
        stderr: err.message
      });
    } finally {
      setTestLoading(false);
    }
  };

  // Stage PR
  const handlePreparePr = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prTitle.trim()) return;
    setPrLoading(true);
    setErrorBanner(null);
    try {
      const res = await api.devPreparePr(repoPath, prTitle, prBody, prBranch || undefined);
      setPrResult(res);
    } catch (err: any) {
      setErrorBanner(`PR preparation error: ${err.message}`);
    } finally {
      setPrLoading(false);
    }
  };

  const renderTree = (node: any, depth = 0) => {
    if (!node) return null;
    const isDir = node.type === 'directory';
    return (
      <div key={node.path} style={{ marginLeft: `${depth * 14}px` }} className="py-0.5 text-xs">
        <div className="flex items-center space-x-1.5 hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] px-1.5 py-0.5 rounded-lg cursor-pointer group transition-colors">
          {isDir ? (
            <FolderTree className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
          ) : (
            <FileCode className="w-3.5 h-3.5 text-[#6B7280] dark:text-[#B1BDCA]" />
          )}
          <span className="font-mono text-[#0D1117] dark:text-[#F5F7FA] group-hover:text-blue-600 dark:group-hover:text-blue-400">
            {node.name}
          </span>
          {node.size !== undefined && !isDir && (
            <span className="text-[10px] text-[#9CA3AF] font-mono">
              ({node.size > 1024 ? `${(node.size / 1024).toFixed(1)} KB` : `${node.size} B`})
            </span>
          )}
        </div>
        {node.children && node.children.map((child: any) => renderTree(child, depth + 1))}
      </div>
    );
  };

  return (
    <div className="flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Top Header Bar */}
      <div className="px-6 py-4 border-b border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] flex items-center justify-between flex-shrink-0">
        <div className="flex items-center space-x-3">
          <div className="w-9 h-9 rounded-xl bg-blue-500/10 text-blue-600 dark:text-blue-400 flex items-center justify-center font-bold">
            <Code2 className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-bold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
              <span>AI Developer Mode</span>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 border border-emerald-500/20 font-mono">
                LOCAL BOUNDED
              </span>
            </h2>
            <p className="text-xs text-[#6B7280] dark:text-[#B1BDCA]">
              Autonomous repository inspection, code search, diff proposals, bounded test runs &amp; PR isolation
            </p>
          </div>
        </div>

        {/* Repository Path Input */}
        <div className="flex items-center space-x-2">
          <span className="text-xs font-semibold text-[#6B7280] dark:text-[#B1BDCA] font-mono">Repo:</span>
          <input
            type="text"
            value={repoPath}
            onChange={e => setRepoPath(e.target.value)}
            className="w-72 px-3 py-1.5 rounded-xl text-xs font-mono bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
          />
          <button
            onClick={() => handleInspect()}
            disabled={treeLoading}
            className="px-3 py-1.5 rounded-xl text-xs font-medium bg-[#F1F5F9] hover:bg-[#F1F5F9] dark:bg-[#2E3A48] dark:hover:bg-[#232630] text-[#0D1117] dark:text-[#F5F7FA] border border-[#E2E8F0] dark:border-[#354252] flex items-center space-x-1.5 transition-colors shadow-2xs"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${treeLoading ? 'animate-spin' : ''}`} />
            <span>Inspect</span>
          </button>
        </div>
      </div>

      {/* Tabs Bar */}
      <div className="px-6 border-b border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC]/60 dark:bg-[#242D38]/60 flex space-x-1 flex-shrink-0">
        <button
          onClick={() => setActiveTab('explorer')}
          className={`px-4 py-2.5 text-xs font-medium border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'explorer'
              ? 'border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
              : 'border-transparent text-[#6B7280] hover:text-[#0D1117] dark:hover:text-[#F3F4F6]'
          }`}
        >
          <FolderTree className="w-3.5 h-3.5" />
          <span>Codebase Explorer</span>
        </button>

        <button
          onClick={() => setActiveTab('search')}
          className={`px-4 py-2.5 text-xs font-medium border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'search'
              ? 'border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
              : 'border-transparent text-[#6B7280] hover:text-[#0D1117] dark:hover:text-[#F3F4F6]'
          }`}
        >
          <Search className="w-3.5 h-3.5" />
          <span>Code Search</span>
        </button>

        <button
          onClick={() => setActiveTab('patch')}
          className={`px-4 py-2.5 text-xs font-medium border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'patch'
              ? 'border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
              : 'border-transparent text-[#6B7280] hover:text-[#0D1117] dark:hover:text-[#F3F4F6]'
          }`}
        >
          <FileCheck className="w-3.5 h-3.5" />
          <span>Diff &amp; Patch Proposal</span>
        </button>

        <button
          onClick={() => setActiveTab('tests')}
          className={`px-4 py-2.5 text-xs font-medium border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'tests'
              ? 'border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
              : 'border-transparent text-[#6B7280] hover:text-[#0D1117] dark:hover:text-[#F3F4F6]'
          }`}
        >
          <Play className="w-3.5 h-3.5" />
          <span>Sandboxed Test Runner</span>
        </button>

        <button
          onClick={() => setActiveTab('pr')}
          className={`px-4 py-2.5 text-xs font-medium border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'pr'
              ? 'border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
              : 'border-transparent text-[#6B7280] hover:text-[#0D1117] dark:hover:text-[#F3F4F6]'
          }`}
        >
          <GitPullRequest className="w-3.5 h-3.5" />
          <span>GitHub PR Staging</span>
        </button>
      </div>

      {/* Main Tab Content */}
      <div className="flex-1 overflow-y-auto p-6">
        {/* Inline Error Banner */}
        {errorBanner && (
          <div className="mb-4 p-3 rounded-2xl bg-rose-500/10 border border-rose-500/20 flex items-center justify-between text-xs text-rose-800 dark:text-rose-300">
            <div className="flex items-center space-x-2">
              <AlertCircle className="w-4 h-4 text-rose-600 flex-shrink-0" />
              <span>{errorBanner}</span>
            </div>
            <button
              onClick={() => setErrorBanner(null)}
              className="text-rose-500 hover:text-rose-700 font-bold ml-2 text-sm leading-none"
            >
              ✕
            </button>
          </div>
        )}

        {/* 1. CODEBASE EXPLORER */}
        {activeTab === 'explorer' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-[#E2E8F0] dark:border-[#354252]">
              <div className="flex items-center space-x-3">
                <span className="text-xs text-[#6B7280] dark:text-[#B1BDCA]">Max Depth:</span>
                <select
                  value={maxDepth}
                  onChange={e => {
                    const d = Number(e.target.value);
                    setMaxDepth(d);
                    handleInspect(repoPath, d);
                  }}
                  className="px-2.5 py-1 rounded-xl bg-[#F1F5F9] dark:bg-[#2E3A48] text-xs font-mono border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA]"
                >
                  <option value={1}>1 level</option>
                  <option value={2}>2 levels</option>
                  <option value={3}>3 levels</option>
                  <option value={5}>5 levels</option>
                </select>
              </div>

              {treeData?.stats && (
                <div className="flex items-center space-x-4 text-xs text-[#6B7280] dark:text-[#B1BDCA] font-mono">
                  <span>Files: {treeData.stats.total_files}</span>
                  <span>Dirs: {treeData.stats.total_dirs}</span>
                </div>
              )}
            </div>

            <div className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle font-mono text-xs max-h-[600px] overflow-y-auto">
              {treeLoading ? (
                <div className="py-12 flex items-center justify-center space-x-2 text-[#9CA3AF]">
                  <RefreshCw className="w-5 h-5 animate-spin text-blue-600" />
                  <span>Scanning repository structure...</span>
                </div>
              ) : treeData?.structure ? (
                renderTree(treeData.structure)
              ) : (
                <div className="py-8 text-center text-[#9CA3AF]">
                  No directory structure available. Click Inspect above.
                </div>
              )}
            </div>
          </div>
        )}

        {/* 2. CODE SEARCH */}
        {activeTab === 'search' && (
          <div className="space-y-4">
            <form onSubmit={handleSearch} className="flex gap-2">
              <div className="flex-1 relative">
                <Search className="w-4 h-4 absolute left-3 top-3 text-[#9CA3AF]" />
                <input
                  type="text"
                  placeholder="Search code patterns, symbol names, function signatures..."
                  value={searchQuery}
                  onChange={e => setSearchQuery(e.target.value)}
                  className="w-full pl-9 pr-3 py-2 rounded-xl text-xs font-mono bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500 shadow-2xs"
                />
              </div>

              <input
                type="text"
                placeholder="Extensions (e.g. py, ts, json)"
                value={extensionsFilter}
                onChange={e => setExtensionsFilter(e.target.value)}
                className="w-48 px-3 py-2 rounded-xl text-xs font-mono bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] shadow-2xs focus:outline-hidden focus:ring-1 focus:ring-blue-500"
              />

              <button
                type="submit"
                disabled={searchLoading}
                className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-medium text-xs shadow-xs flex items-center space-x-1.5 transition-colors"
              >
                {searchLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
                <span>Find in Code</span>
              </button>
            </form>

            <div className="space-y-3">
              <div className="text-xs font-semibold text-[#6B7280] dark:text-[#B1BDCA]">
                {searchResults.length} Match{searchResults.length === 1 ? '' : 'es'} found
              </div>

              {searchResults.map((match, idx) => (
                <div
                  key={idx}
                  className="p-4 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle font-mono text-xs space-y-1.5"
                >
                  <div className="flex items-center justify-between text-[#6B7280] text-[11px] pb-1 border-b border-[#E2E8F0] dark:border-[#354252]">
                    <span className="font-semibold text-blue-600 dark:text-blue-400">
                      {match.file_path || match.file}
                    </span>
                    <span>Line {match.line_number || match.line}</span>
                  </div>
                  <pre className="text-[#0D1117] dark:text-[#F5F7FA] bg-[#F8FAFC] dark:bg-[#1B222B] border border-[#E2E8F0] dark:border-[#354252] p-2.5 rounded-xl text-[11px] overflow-x-auto">
                    {match.line_content || match.snippet}
                  </pre>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 3. DIFF & PATCH PROPOSAL */}
        {activeTab === 'patch' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <form onSubmit={handleProposePatch} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  Target File Path (relative to repository)
                </label>
                <input
                  type="text"
                  placeholder="e.g. storage.py or frontend/src/types.ts"
                  value={patchFilePath}
                  onChange={e => setPatchFilePath(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl text-xs font-mono bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:ring-1 focus:ring-blue-500 shadow-2xs"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  Change Summary / Motivation
                </label>
                <input
                  type="text"
                  placeholder="e.g. Add validation for empty strings before writing"
                  value={patchSummary}
                  onChange={e => setPatchSummary(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl text-xs bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:ring-1 focus:ring-blue-500 shadow-2xs"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  New File Content (Full or Replacement)
                </label>
                <textarea
                  rows={14}
                  value={patchContent}
                  onChange={e => setPatchContent(e.target.value)}
                  placeholder="Paste or write the new updated file content here..."
                  className="w-full p-3 rounded-xl text-xs font-mono bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:ring-1 focus:ring-blue-500 shadow-2xs"
                />
              </div>

              <button
                type="submit"
                disabled={patchLoading}
                className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-semibold text-xs shadow-xs flex items-center justify-center space-x-2 transition-colors"
              >
                {patchLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <FileCheck className="w-3.5 h-3.5" />}
                <span>Generate Unified Diff &amp; Proposal</span>
              </button>
            </form>

            {/* Diff Preview */}
            <div className="flex flex-col h-full space-y-2">
              <label className="text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] flex items-center justify-between">
                <span>Unified Diff Preview</span>
                {patchProposal && (
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/20 font-mono">
                    Proposal ID: {patchProposal.proposal_id?.slice(0, 8)}
                  </span>
                )}
              </label>

              <div className="flex-1 p-4 rounded-2xl bg-[#0B0C0E] text-zinc-100 font-mono text-xs overflow-y-auto max-h-[500px] border border-[#232630]">
                {patchProposal?.diff ? (
                  <pre className="whitespace-pre-wrap leading-relaxed text-[11px]">
                    {patchProposal.diff.split('\n').map((line: string, i: number) => {
                      let color = 'text-zinc-300';
                      if (line.startsWith('+') && !line.startsWith('+++')) color = 'text-emerald-400 bg-emerald-950/30';
                      if (line.startsWith('-') && !line.startsWith('---')) color = 'text-rose-400 bg-rose-950/30';
                      if (line.startsWith('@@')) color = 'text-cyan-400 font-bold';
                      return (
                        <div key={i} className={color}>
                          {line}
                        </div>
                      );
                    })}
                  </pre>
                ) : (
                  <div className="py-20 text-center text-zinc-600">
                    Propose a patch on the left to see the unified diff with rollback guarantee.
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* 4. SANDBOXED TEST RUNNER */}
        {activeTab === 'tests' && (
          <div className="space-y-4">
            <div className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-xs font-bold text-[#0D1117] dark:text-[#F5F7FA] uppercase tracking-wider font-mono">
                    Bounded Test Runner
                  </h4>
                  <p className="text-xs text-[#6B7280] dark:text-[#B1BDCA]">
                    Executes test suites in an isolated subprocess with timeout and memory boundaries
                  </p>
                </div>

                <div className="flex items-center space-x-2">
                  <select
                    value={testFramework}
                    onChange={e => setTestFramework(e.target.value as any)}
                    className="px-3 py-1.5 rounded-xl text-xs font-mono bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA]"
                  >
                    <option value="python -m unittest discover tests">Python unittest (discover tests)</option>
                    <option value="pytest">pytest</option>
                    <option value="npm test">npm test</option>
                  </select>

                  <button
                    onClick={handleRunTests}
                    disabled={testLoading}
                    className="px-4 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-xs flex items-center space-x-1.5 transition-colors disabled:opacity-50"
                  >
                    {testLoading ? (
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <Play className="w-3.5 h-3.5 fill-current" />
                    )}
                    <span>Run Suite</span>
                  </button>
                </div>
              </div>

              <div>
                <input
                  type="text"
                  placeholder="Or enter custom test command (e.g. .venv/bin/python -m unittest tests/test_milestone5_autonomous.py)"
                  value={customTestCmd}
                  onChange={e => setCustomTestCmd(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-xl text-xs font-mono bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                />
              </div>
            </div>

            {/* Test Results Output */}
            {testResult && (
              <div className="space-y-3">
                <div
                  className={`p-3.5 rounded-2xl border flex items-center justify-between text-xs ${
                    testResult.passed
                      ? 'bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 border-emerald-500/20'
                      : 'bg-rose-500/10 text-rose-800 dark:text-rose-300 border-rose-500/20'
                  }`}
                >
                  <div className="flex items-center space-x-2">
                    {testResult.passed ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    ) : (
                      <XCircle className="w-4 h-4 text-rose-600" />
                    )}
                    <span className="font-semibold">
                      {testResult.passed ? 'Test Suite Passed' : 'Test Suite Failed'} (Exit Code: {testResult.exit_code})
                    </span>
                  </div>
                  {(testResult.duration_seconds !== undefined || testResult.duration_ms !== undefined) && (
                    <span className="font-mono text-[11px]">
                      {testResult.duration_seconds !== undefined ? `${testResult.duration_seconds}s` : `${(testResult.duration_ms / 1000).toFixed(2)}s`} duration
                    </span>
                  )}
                </div>

                <div className="p-4 rounded-2xl bg-[#0B0C0E] border border-[#232630] text-zinc-200 font-mono text-xs overflow-x-auto max-h-[500px]">
                  <pre className="whitespace-pre-wrap leading-relaxed text-[11px]">
                    {testResult.output || testResult.stdout || testResult.stderr || 'No output produced.'}
                  </pre>
                </div>
              </div>
            )}
          </div>
        )}

        {/* 5. GITHUB PR STAGING */}
        {activeTab === 'pr' && (
          <div className="max-w-2xl mx-auto space-y-4">
            <div className="p-4 rounded-2xl bg-blue-500/10 border border-blue-500/20 text-xs text-blue-900 dark:text-blue-300 flex items-start space-x-3">
              <ShieldCheck className="w-4 h-4 text-blue-600 flex-shrink-0 mt-0.5" />
              <div>
                <span className="font-semibold">Isolated Branch Guarantee:</span> All PR patches are created on dedicated branches prefixed with <code className="font-mono bg-blue-500/20 px-1 py-0.2 rounded">omniact-patch-*</code>. The primary working branch is never modified directly.
              </div>
            </div>

            <form onSubmit={handlePreparePr} className="space-y-4 bg-white dark:bg-[#242D38] p-6 rounded-2xl border border-[#E2E8F0] dark:border-[#354252] shadow-subtle">
              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  PR Title
                </label>
                <input
                  type="text"
                  placeholder="e.g. fix(storage): add robust fallback for atomic file writes"
                  value={prTitle}
                  onChange={e => setPrTitle(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl text-xs bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  Custom Branch Name (Optional)
                </label>
                <input
                  type="text"
                  placeholder="Auto-generated if empty (e.g. omniact-patch-xyz)"
                  value={prBranch}
                  onChange={e => setPrBranch(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl text-xs font-mono bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  PR Body / Description
                </label>
                <textarea
                  rows={4}
                  placeholder="Detailed description of changes, motivation, and verification steps..."
                  value={prBody}
                  onChange={e => setPrBody(e.target.value)}
                  className="w-full p-3 rounded-xl text-xs bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                />
              </div>

              <button
                type="submit"
                disabled={prLoading}
                className="w-full py-2.5 rounded-xl bg-[#0D1117] hover:bg-black text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] dark:hover:bg-zinc-100 font-semibold text-xs shadow-xs flex items-center justify-center space-x-2 transition-colors disabled:opacity-50"
              >
                {prLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <GitPullRequest className="w-3.5 h-3.5" />}
                <span>Stage Isolated PR Branch</span>
              </button>
            </form>

            {prResult && (
              <div className="p-4 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 text-xs space-y-2">
                <div className="flex items-center space-x-2 text-emerald-800 dark:text-emerald-300 font-semibold">
                  <CheckCircle2 className="w-4 h-4" />
                  <span>PR Branch Successfully Prepared!</span>
                </div>
                <div className="font-mono text-[11px] text-[#6B7280] dark:text-[#B1BDCA]">
                  Branch: <span className="font-bold text-blue-600 dark:text-blue-400">{prResult.branch_name}</span>
                </div>
                {prResult.message && (
                  <div className="text-[11px] text-[#6B7280] dark:text-[#B1BDCA] pt-1 border-t border-emerald-500/20">
                    {prResult.message}
                  </div>
                )}
                {prResult.commit_sha && (
                  <div className="font-mono text-[11px] text-[#6B7280] dark:text-[#B1BDCA]">
                    Commit SHA: {prResult.commit_sha}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
