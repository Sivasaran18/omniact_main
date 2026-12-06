import React, { useEffect, useState, useRef } from 'react';
import {
  FolderPlus,
  Search,
  BookOpen,
  Trash2,
  FileText,
  Presentation,
  FileSpreadsheet,
  Database,
  UploadCloud,
  CheckCircle2,
  Loader2,
  ArrowRight,
  ExternalLink,
  Sparkles,
  ChevronLeft,
  X,
  Layers,
  CheckSquare,
  CalendarClock,
  GitBranch,
  BrainCircuit,
  Users,
  Plus,
  ShieldCheck,
} from 'lucide-react';
import { api } from '../../api/client';
import { KnowledgeDocument, KnowledgeProject, RagAnswer, RagCitation, UnifiedProjectItem } from '../../types';
import { useApp } from '../../context/AppContext';

export const KnowledgeView: React.FC = () => {
  const { openFilePreview } = useApp();
  const [projects, setProjects] = useState<KnowledgeProject[]>([]);
  const [selectedProject, setSelectedProject] = useState<KnowledgeProject | null>(null);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState<'projects' | 'search'>('projects');

  // Create Project State
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newProjectName, setNewProjectName] = useState('');
  const [newProjectDesc, setNewProjectDesc] = useState('');
  const [creating, setCreating] = useState(false);

  // Q&A / Search State
  const [query, setQuery] = useState('');
  const [querying, setQuerying] = useState(false);
  const [queryResult, setQueryResult] = useState<RagAnswer | null>(null);

  // Project Sub Tabs & Unified Workspace
  const [projectSubTab, setProjectSubTab] = useState<'docs' | 'workspace' | 'team'>('docs');
  const [unifiedData, setUnifiedData] = useState<UnifiedProjectItem | null>(null);
  const [teamMembers, setTeamMembers] = useState<any[]>([]);
  const [teamStatus, setTeamStatus] = useState<any>(null);
  const [showLinkModal, setShowLinkModal] = useState(false);
  const [linkType, setLinkType] = useState('task');
  const [linkId, setLinkId] = useState('');
  const [linkMetaTitle, setLinkMetaTitle] = useState('');
  const [newMemKey, setNewMemKey] = useState('');
  const [newMemVal, setNewMemVal] = useState('');

  // Upload state
  const [isUploading, setIsUploading] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchProjects = async () => {
    setLoading(true);
    try {
      const res = await api.getKnowledgeProjects();
      setProjects(res.projects || []);
      if (selectedProject) {
        const updated = (res.projects || []).find(p => p.id === selectedProject.id);
        if (updated) {
          const details = await api.getKnowledgeProjectDetails(updated.id);
          setSelectedProject(details.project);
        }
      }
    } catch (err) {
      console.error('Failed to fetch knowledge projects:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProjects();
  }, []);

  const fetchUnifiedWorkspace = async (projId: string) => {
    try {
      const res = await api.getUnifiedProject(projId);
      if (res && res.project) {
        setUnifiedData(res.project);
      }
    } catch (err) {
      console.error('Failed to load unified project items:', err);
    }
  };

  const fetchTeamInfo = async (projId: string) => {
    try {
      const membersRes = await api.getProjectMembers(projId);
      if (membersRes && membersRes.members) {
        setTeamMembers(membersRes.members);
      }
      const statusRes = await api.getTeamStatus();
      setTeamStatus(statusRes);
    } catch (err) {
      console.error('Failed to load team status:', err);
    }
  };

  const handleSelectProject = async (proj: KnowledgeProject) => {
    setLoading(true);
    try {
      const details = await api.getKnowledgeProjectDetails(proj.id);
      setSelectedProject(details.project);
      setQueryResult(null);
      setQuery('');
      fetchUnifiedWorkspace(proj.id);
      fetchTeamInfo(proj.id);
    } catch (err) {
      console.error('Failed to load project details:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleLinkItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject || !linkId.trim()) return;
    try {
      await api.linkProjectItem(selectedProject.id, linkType, linkId.trim(), { title: linkMetaTitle.trim() || undefined });
      setShowLinkModal(false);
      setLinkId('');
      setLinkMetaTitle('');
      fetchUnifiedWorkspace(selectedProject.id);
    } catch (err: any) {
      alert(`Failed to link item: ${err.message}`);
    }
  };

  const handleSetMemory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject || !newMemKey.trim() || !newMemVal.trim()) return;
    try {
      await api.setProjectMemory(selectedProject.id, newMemKey.trim(), newMemVal.trim());
      setNewMemKey('');
      setNewMemVal('');
      fetchUnifiedWorkspace(selectedProject.id);
    } catch (err: any) {
      alert(`Failed to save project memory: ${err.message}`);
    }
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjectName.trim()) return;
    setCreating(true);
    try {
      const res = await api.createKnowledgeProject(newProjectName.trim(), newProjectDesc.trim());
      setShowCreateModal(false);
      setNewProjectName('');
      setNewProjectDesc('');
      await fetchProjects();
      if (res.project) {
        handleSelectProject(res.project);
      }
    } catch (err: any) {
      alert(`Could not create project: ${err.message}`);
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteProject = async (projectId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm('Are you sure you want to delete this knowledge project? Indexed documents will remain in your workspace.')) {
      return;
    }
    try {
      await api.deleteKnowledgeProject(projectId);
      if (selectedProject?.id === projectId) {
        setSelectedProject(null);
      }
      await fetchProjects();
    } catch (err: any) {
      alert(`Delete failed: ${err.message}`);
    }
  };

  const handleProjectFileUpload = async (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0 || !selectedProject) return;
    setIsUploading(true);
    setUploadError(null);
    setUploadSuccess(null);
    try {
      const filesArray = Array.from(fileList);
      const res = await api.uploadFiles(filesArray, selectedProject.id);
      setUploadSuccess(`Indexed ${res.count} document(s) into ${selectedProject.name}.`);
      await fetchProjects();
      setTimeout(() => setUploadSuccess(null), 4000);
    } catch (err: any) {
      setUploadError(err.message || 'Upload failed');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleRemoveDoc = async (docId: string) => {
    if (!selectedProject) return;
    try {
      await api.removeDocumentFromProject(selectedProject.id, docId);
      await fetchProjects();
    } catch (err: any) {
      alert(`Could not remove document: ${err.message}`);
    }
  };

  const handleRunQuery = async () => {
    if (!query.trim()) return;
    setQuerying(true);
    try {
      const res = await api.queryKnowledge(
        query.trim(),
        selectedProject ? selectedProject.id : undefined,
        4
      );
      setQueryResult(res);
    } catch (err: any) {
      alert(`Query failed: ${err.message}`);
    } finally {
      setQuerying(false);
    }
  };

  const getFormatBadge = (fmt: string) => {
    const f = fmt.toLowerCase();
    if (f === 'pdf') return 'bg-rose-500/10 text-rose-700 dark:text-rose-400 border-rose-500/20';
    if (f === 'pptx') return 'bg-amber-500/10 text-amber-700 dark:text-amber-400 border-amber-500/20';
    if (['xlsx', 'xls'].includes(f)) return 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border-emerald-500/20';
    if (['csv', 'tsv'].includes(f)) return 'bg-teal-500/10 text-teal-700 dark:text-teal-400 border-teal-500/20';
    return 'bg-blue-500/10 text-blue-700 dark:text-blue-400 border-blue-500/20';
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Top action toolbar */}
      <div className="px-6 py-4 border-b border-[#E2E8F0] dark:border-[#354252] flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 bg-white/80 dark:bg-[#242D38]/80 backdrop-blur-md">
        <div className="flex items-center space-x-2">
          {selectedProject ? (
            <button
              onClick={() => { setSelectedProject(null); setQueryResult(null); }}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
            >
              <ChevronLeft className="w-4 h-4" />
              <span>All Projects</span>
            </button>
          ) : (
            <div className="flex items-center space-x-1 bg-[#F1F5F9] dark:bg-[#2E3A48] p-1 rounded-xl border border-[#E2E8F0] dark:border-[#354252] text-xs">
              <button
                onClick={() => { setActiveTab('projects'); setQueryResult(null); }}
                className={`px-3 py-1 rounded-lg font-semibold text-[11px] transition-all ${
                  activeTab === 'projects'
                    ? 'bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] shadow-2xs'
                    : 'text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white'
                }`}
              >
                Project Workspaces
              </button>
              <button
                onClick={() => { setActiveTab('search'); setQueryResult(null); }}
                className={`px-3 py-1 rounded-lg font-semibold text-[11px] transition-all ${
                  activeTab === 'search'
                    ? 'bg-white dark:bg-[#242D38] text-[#0D1117] dark:text-[#F5F7FA] shadow-2xs'
                    : 'text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white'
                }`}
              >
                Global Semantic Search
              </button>
            </div>
          )}
        </div>

        {!selectedProject && activeTab === 'projects' && (
          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center space-x-1.5 px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-black dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] dark:hover:bg-zinc-100 text-white shadow-xs transition-colors"
          >
            <FolderPlus className="w-3.5 h-3.5" />
            <span>Create Project</span>
          </button>
        )}
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6">
        <div className="max-w-5xl mx-auto space-y-6">
          {/* Selected Project Details View */}
          {selectedProject ? (
            <div className="space-y-6 animate-in fade-in">
              {/* Project Header Banner */}
              <div className="p-6 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                <div>
                  <div className="flex items-center space-x-2 mb-1">
                    <span className="px-2.5 py-0.5 rounded-full bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20 text-[10px] font-bold uppercase tracking-wider font-mono">
                      Knowledge Workspace
                    </span>
                    <span className="text-[11px] font-mono text-[#9CA3AF]">{selectedProject.id}</span>
                  </div>
                  <h2 className="text-xl font-bold text-[#0D1117] dark:text-[#F5F7FA]">{selectedProject.name}</h2>
                  <p className="text-xs text-[#6B7280] dark:text-[#B1BDCA] mt-1">{selectedProject.description || 'No description provided.'}</p>
                </div>

                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    disabled={isUploading}
                    className="flex items-center space-x-1.5 px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white shadow-xs transition-colors disabled:opacity-50"
                  >
                    {isUploading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <UploadCloud className="w-3.5 h-3.5" />}
                    <span>Add Documents</span>
                  </button>
                  <button
                    onClick={e => handleDeleteProject(selectedProject.id, e)}
                    className="p-2 text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/30 rounded-xl transition-colors"
                    title="Delete project"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Project Sub Tabs Navigation */}
              <div className="flex border-b border-[#E2E8F0] dark:border-[#354252] space-x-1">
                <button
                  onClick={() => setProjectSubTab('docs')}
                  className={`px-4 py-2.5 text-xs font-semibold border-b-2 flex items-center space-x-2 transition-colors ${
                    projectSubTab === 'docs'
                      ? 'border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
                      : 'border-transparent text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-[#F3F4F6]'
                  }`}
                >
                  <BookOpen className="w-3.5 h-3.5" />
                  <span>Documents &amp; Grounded RAG ({selectedProject.documents?.length || 0})</span>
                </button>

                <button
                  onClick={() => {
                    setProjectSubTab('workspace');
                    fetchUnifiedWorkspace(selectedProject.id);
                  }}
                  className={`px-4 py-2.5 text-xs font-semibold border-b-2 flex items-center space-x-2 transition-colors ${
                    projectSubTab === 'workspace'
                      ? 'border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
                      : 'border-transparent text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-[#F3F4F6]'
                  }`}
                >
                  <Layers className="w-3.5 h-3.5" />
                  <span>Unified Workspace (Tasks, Repos, Memory)</span>
                </button>

                <button
                  onClick={() => {
                    setProjectSubTab('team');
                    fetchTeamInfo(selectedProject.id);
                  }}
                  className={`px-4 py-2.5 text-xs font-semibold border-b-2 flex items-center space-x-2 transition-colors ${
                    projectSubTab === 'team'
                      ? 'border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
                      : 'border-transparent text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-[#F3F4F6]'
                  }`}
                >
                  <Users className="w-3.5 h-3.5" />
                  <span>Team &amp; RBAC</span>
                </button>
              </div>

              {/* Hidden file input for project uploads */}
              <input
                type="file"
                ref={fileInputRef}
                multiple
                onChange={e => handleProjectFileUpload(e.target.files)}
                className="hidden"
                accept=".pdf,.docx,.pptx,.xlsx,.xls,.csv,.tsv,.txt,.md,.png,.jpg,.jpeg,.webp"
              />

              {uploadSuccess && (
                <div className="p-3.5 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-800 dark:text-emerald-300 text-xs flex items-center space-x-2">
                  <CheckCircle2 className="w-4 h-4 flex-shrink-0 text-emerald-600" />
                  <span>{uploadSuccess}</span>
                </div>
              )}

              {/* SUB TAB 1: DOCUMENTS & GROUNDED RAG */}
              {projectSubTab === 'docs' && (
                <>
                  {/* Grounded RAG Query Section */}
                  <div className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-4">
                    <div className="flex items-center space-x-2 text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
                      <Sparkles className="w-4 h-4 text-blue-600" />
                      <span>Ask {selectedProject.name} (Grounded Local Vector RAG)</span>
                    </div>

                    <div className="flex items-center space-x-2">
                      <input
                        type="text"
                        value={query}
                        onChange={e => setQuery(e.target.value)}
                        onKeyDown={e => e.key === 'Enter' && handleRunQuery()}
                        placeholder="Ask a question grounded in this project's documents..."
                        className="flex-1 text-xs px-4 py-2.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] focus:border-blue-500 focus:outline-hidden text-[#0D1117] dark:text-[#F5F7FA]"
                      />
                      <button
                        onClick={handleRunQuery}
                        disabled={querying || !query.trim()}
                        className="flex items-center space-x-1.5 px-4 py-2.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-black dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] dark:hover:bg-zinc-100 text-white disabled:opacity-40 transition-colors shadow-xs"
                      >
                        {querying ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <ArrowRight className="w-3.5 h-3.5" />}
                        <span>Query</span>
                      </button>
                    </div>

                    {/* Grounded Answer Card */}
                    {queryResult && (
                      <div className="mt-4 p-4 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] space-y-3 animate-in fade-in">
                        <div className="flex items-center justify-between text-xs font-bold text-[#0D1117] dark:text-[#F5F7FA]">
                          <span>Synthesized Response</span>
                          <span className="text-[10px] text-emerald-600 dark:text-emerald-400 font-semibold uppercase tracking-wider font-mono">
                            ✓ Grounded in {queryResult.citations.length} verified excerpts
                          </span>
                        </div>

                        <p className="text-xs sm:text-sm text-[#4B5563] dark:text-[#F5F7FA] leading-relaxed whitespace-pre-wrap">
                          {queryResult.answer}
                        </p>

                        {/* Citations List */}
                        {queryResult.citations && queryResult.citations.length > 0 && (
                          <div className="pt-3 border-t border-[#E2E8F0] dark:border-[#354252] space-y-2">
                            <span className="text-[10.5px] font-semibold text-[#6B7280] dark:text-[#B1BDCA] uppercase tracking-wider font-mono">
                              Source Citations:
                            </span>
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                              {queryResult.citations.map((c, cIdx) => (
                                <div
                                  key={cIdx}
                                  onClick={() => openFilePreview(c.source_file, c.source_file.split('/').pop() || c.source_file)}
                                  className="p-3 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs hover:border-blue-500/40 cursor-pointer transition-all shadow-2xs"
                                >
                                  <div className="flex items-center justify-between mb-1">
                                    <span className="font-bold text-blue-600 dark:text-blue-400 text-[11px] font-mono">
                                      [{c.index}] {c.source_file.split('/').pop()}
                                    </span>
                                    <span className="text-[10px] font-mono text-[#9CA3AF]">
                                      {(c.similarity * 100).toFixed(0)}% match
                                    </span>
                                  </div>
                                  <span className="text-[10.5px] font-semibold text-[#4B5563] dark:text-[#B1BDCA] block mb-1">
                                    {c.section_label}
                                  </span>
                                  <p className="text-[11px] text-[#6B7280] dark:text-[#B1BDCA] line-clamp-2 italic">
                                    "{c.text}"
                                  </p>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Linked Documents List */}
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-xs font-bold text-[#0D1117] dark:text-[#F5F7FA] uppercase tracking-wider font-mono">
                        Linked Documents ({selectedProject.documents?.length || 0})
                      </h3>
                    </div>

                    {!selectedProject.documents || selectedProject.documents.length === 0 ? (
                      <div className="p-8 text-center rounded-2xl border border-dashed border-[#E2E8F0] dark:border-[#354252] bg-white/40 dark:bg-[#242D38]/40">
                        <BookOpen className="w-8 h-8 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-2" />
                        <p className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">No documents in this project yet.</p>
                        <p className="text-[11px] text-[#6B7280] dark:text-[#B1BDCA] mt-0.5">Click "Add Documents" to upload PDFs, Word docs, presentations, or spreadsheets.</p>
                      </div>
                    ) : (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        {selectedProject.documents.map((doc, idx) => (
                          <div
                            key={idx}
                            className="p-3.5 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] hover:border-blue-500/40 flex items-center justify-between shadow-subtle transition-all"
                          >
                            <div
                              onClick={() => openFilePreview(doc.file_path, doc.file_name)}
                              className="flex items-center space-x-2.5 truncate cursor-pointer flex-1 mr-2"
                            >
                              <span className={`px-2 py-0.5 rounded-md text-[9.5px] font-bold uppercase border font-mono ${getFormatBadge(doc.format)}`}>
                                {doc.format}
                              </span>
                              <div className="truncate">
                                <h4 className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA] truncate hover:text-blue-600 transition-colors">
                                  {doc.file_name}
                                </h4>
                                <p className="text-[10px] text-[#6B7280] dark:text-[#B1BDCA] font-mono">
                                  {doc.chunk_count} vector chunks indexed
                                </p>
                              </div>
                            </div>

                            <button
                              onClick={() => handleRemoveDoc(doc.id)}
                              className="p-1.5 text-[#9CA3AF] hover:text-rose-500 rounded-lg transition-colors"
                              title="Remove from project"
                            >
                              <X className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </>
              )}

              {/* SUB TAB 2: UNIFIED WORKSPACE (TASKS, REPOS, MEMORY) */}
              {projectSubTab === 'workspace' && (
                <div className="space-y-6">
                  {/* Top Action Bar */}
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="text-xs font-bold text-[#0D1117] dark:text-[#F5F7FA] uppercase tracking-wider font-mono">
                        Unified Workspace Ecosystem
                      </h3>
                      <p className="text-xs text-[#6B7280] dark:text-[#B1BDCA]">
                        Tasks, automations, code repositories &amp; project-scoped durable memory
                      </p>
                    </div>

                    <button
                      onClick={() => setShowLinkModal(true)}
                      className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-black text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] dark:hover:bg-zinc-100 flex items-center space-x-1.5 shadow-xs transition-colors"
                    >
                      <Plus className="w-3.5 h-3.5" />
                      <span>Link Item to Project</span>
                    </button>
                  </div>

                  {/* Linked Tasks */}
                  <div className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
                        <CheckSquare className="w-4 h-4 text-emerald-500" />
                        <span>Linked Tasks ({unifiedData?.tasks?.length || 0})</span>
                      </span>
                    </div>

                    {unifiedData?.tasks && unifiedData.tasks.length > 0 ? (
                      <div className="space-y-2">
                        {unifiedData.tasks.map((t: any, idx: number) => (
                          <div
                            key={idx}
                            className="p-3 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between text-xs"
                          >
                            <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
                              {t.title || t.task_id || `Task #${idx + 1}`}
                            </span>
                            <span className="text-[10px] text-[#9CA3AF] font-mono">
                              ID: {t.task_id}
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="py-4 text-center text-xs text-[#9CA3AF]">
                        No tasks linked to this project yet. Click "Link Item to Project" above.
                      </div>
                    )}
                  </div>

                  {/* Linked Repositories */}
                  <div className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
                        <GitBranch className="w-4 h-4 text-blue-500" />
                        <span>Linked Repositories ({unifiedData?.repositories?.length || 0})</span>
                      </span>
                    </div>

                    {unifiedData?.repositories && unifiedData.repositories.length > 0 ? (
                      <div className="space-y-2">
                        {unifiedData.repositories.map((repo: any, idx: number) => (
                          <div
                            key={idx}
                            className="p-3 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between text-xs font-mono"
                          >
                            <span className="text-blue-600 dark:text-blue-400 font-semibold">
                              {repo.repo_name || repo.item_id}
                            </span>
                            <span className="text-[10px] text-[#9CA3AF]">
                              {repo.linked_at ? new Date(repo.linked_at).toLocaleDateString() : 'Active'}
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="py-4 text-center text-xs text-[#9CA3AF]">
                        No repositories linked yet. Link a local git repository path.
                      </div>
                    )}
                  </div>

                  {/* Project-Scoped Durable Memory */}
                  <div className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2">
                        <BrainCircuit className="w-4 h-4 text-indigo-500" />
                        <span>Project-Scoped Memory ({Object.keys(unifiedData?.project_memory || {}).length})</span>
                      </span>
                    </div>

                    <form onSubmit={handleSetMemory} className="flex gap-2">
                      <input
                        type="text"
                        placeholder="Key (e.g. tech_stack)"
                        value={newMemKey}
                        onChange={e => setNewMemKey(e.target.value)}
                        className="w-44 px-3 py-1.5 rounded-xl text-xs bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                      />
                      <input
                        type="text"
                        placeholder="Value (e.g. Next.js + FastAPI + Postgres)"
                        value={newMemVal}
                        onChange={e => setNewMemVal(e.target.value)}
                        className="flex-1 px-3 py-1.5 rounded-xl text-xs bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                      />
                      <button
                        type="submit"
                        className="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 text-white transition-colors shadow-xs"
                      >
                        Set Memory
                      </button>
                    </form>

                    {unifiedData?.project_memory && Object.keys(unifiedData.project_memory).length > 0 ? (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mt-2">
                        {Object.entries(unifiedData.project_memory).map(([k, v], idx) => (
                          <div
                            key={idx}
                            className="p-3 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs"
                          >
                            <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400 block mb-0.5">
                              {k}
                            </span>
                            <span className="text-[#4B5563] dark:text-[#F5F7FA]">
                              {typeof v === 'object' ? JSON.stringify(v) : String(v)}
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="py-4 text-center text-xs text-[#9CA3AF]">
                        No project memory recorded yet. Add facts above to guide the agent in this project.
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* SUB TAB 3: TEAM & RBAC */}
              {projectSubTab === 'team' && (
                <div className="space-y-4">
                  <div className="p-4 rounded-2xl bg-blue-500/10 border border-blue-500/20 text-xs text-blue-900 dark:text-blue-200 flex items-start space-x-3">
                    <ShieldCheck className="w-4 h-4 text-blue-600 flex-shrink-0 mt-0.5" />
                    <div>
                      <span className="font-semibold">Local-First Default Architecture:</span> OMNIACT operates in local-first single-user default mode with zero simulated multi-tenant claims. Full RBAC authorization matrix (Owner, Admin, Editor, Viewer) is enforced for workspace integrity.
                    </div>
                  </div>

                  <div className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-3">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-2 font-mono">
                      <Users className="w-4 h-4 text-[#6B7280]" />
                      <span>Project Members &amp; Permissions</span>
                    </h3>

                    <div className="space-y-2">
                      {teamMembers.map((m: any, idx: number) => (
                        <div
                          key={idx}
                          className="p-3 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between text-xs"
                        >
                          <div>
                            <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA]">
                              {m.user_id}
                            </span>
                            <span className="text-[10px] text-[#9CA3AF] block mt-0.5">
                              Joined {new Date(m.joined_at || Date.now()).toLocaleDateString()}
                            </span>
                          </div>

                          <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider bg-amber-500/10 text-amber-700 dark:text-amber-300 border border-amber-500/20 font-mono">
                            {m.role || 'OWNER'}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          ) : activeTab === 'projects' ? (
            /* Projects Grid */
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-bold text-[#0D1117] dark:text-[#F5F7FA]">Project Knowledge Workspaces</h3>
                  <p className="text-xs text-[#6B7280] dark:text-[#B1BDCA]">Group documents and datasets for isolated semantic search and agent context.</p>
                </div>
              </div>

              {loading ? (
                <div className="text-center py-12 text-xs text-[#6B7280] dark:text-[#B1BDCA]">Loading knowledge workspaces...</div>
              ) : projects.length === 0 ? (
                <div className="text-center py-16 p-8 rounded-2xl border border-dashed border-[#E2E8F0] dark:border-[#354252] bg-white/40 dark:bg-[#242D38]/40">
                  <BookOpen className="w-10 h-10 text-[#D1D5DB] dark:text-zinc-700 mx-auto mb-2" />
                  <p className="text-xs font-semibold text-[#0D1117] dark:text-[#F5F7FA]">No knowledge projects created yet.</p>
                  <p className="text-[11px] text-[#6B7280] dark:text-[#B1BDCA] mt-1">Create your first project to organize research, presentations, or financial spreadsheets!</p>
                  <button
                    onClick={() => setShowCreateModal(true)}
                    className="mt-4 px-4 py-2 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-black text-white dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] dark:hover:bg-zinc-100 shadow-xs transition-colors"
                  >
                    Create Knowledge Project
                  </button>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {projects.map((proj, idx) => (
                    <div
                      key={idx}
                      onClick={() => handleSelectProject(proj)}
                      className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] hover:border-blue-500/40 hover:shadow-card-hover cursor-pointer transition-all flex flex-col justify-between"
                    >
                      <div>
                        <div className="flex items-center justify-between mb-3">
                          <span className="p-2.5 rounded-xl bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20">
                            <BookOpen className="w-4 h-4" />
                          </span>
                          <span className="px-2 py-0.5 rounded-full bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] text-[10px] font-semibold text-[#6B7280] dark:text-[#B1BDCA] font-mono">
                            {proj.document_count || 0} doc{(proj.document_count || 0) === 1 ? '' : 's'}
                          </span>
                        </div>
                        <h4 className="text-sm font-bold text-[#0D1117] dark:text-[#F5F7FA] mb-1">{proj.name}</h4>
                        <p className="text-xs text-[#6B7280] dark:text-[#B1BDCA] line-clamp-2 leading-relaxed">
                          {proj.description || 'No description provided.'}
                        </p>
                      </div>

                      <div className="flex items-center justify-between pt-4 mt-4 border-t border-[#F4F4F2] dark:border-[#354252] text-[11px]">
                        <span className="text-[#9CA3AF] font-mono">{proj.id}</span>
                        <div className="flex items-center space-x-1.5 text-blue-600 dark:text-blue-400 font-semibold">
                          <span>Open</span>
                          <ArrowRight className="w-3.5 h-3.5" />
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            /* Global Semantic Search Tab */
            <div className="space-y-6">
              <div className="p-6 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-4">
                <div>
                  <h3 className="text-sm font-bold text-[#0D1117] dark:text-[#F5F7FA]">Global Local Vector RAG Search</h3>
                  <p className="text-xs text-[#6B7280] dark:text-[#B1BDCA]">Semantic neural search across all indexed files in your local workspace.</p>
                </div>

                <div className="flex items-center space-x-2">
                  <div className="relative flex-1">
                    <Search className="w-4 h-4 absolute left-3 top-3 text-[#9CA3AF]" />
                    <input
                      type="text"
                      value={query}
                      onChange={e => setQuery(e.target.value)}
                      onKeyDown={e => e.key === 'Enter' && handleRunQuery()}
                      placeholder="Ask anything across all ingested documents (e.g. 'What were the Q3 findings?')..."
                      className="w-full text-xs pl-9 pr-4 py-2.5 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] focus:border-blue-500 focus:outline-hidden text-[#0D1117] dark:text-[#F5F7FA]"
                    />
                  </div>
                  <button
                    onClick={handleRunQuery}
                    disabled={querying || !query.trim()}
                    className="flex items-center space-x-1.5 px-4 py-2.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-black dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] dark:hover:bg-zinc-100 text-white disabled:opacity-40 transition-colors shadow-xs"
                  >
                    {querying ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                    <span>Semantic Search</span>
                  </button>
                </div>

                {queryResult && (
                  <div className="mt-4 p-4 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] space-y-3 animate-in fade-in">
                    <div className="flex items-center justify-between text-xs font-bold text-[#0D1117] dark:text-[#F5F7FA]">
                      <span>Synthesized Grounded Answer</span>
                      <span className="text-[10px] text-emerald-600 dark:text-emerald-400 font-semibold uppercase tracking-wider font-mono">
                        ✓ Grounded in {queryResult.citations.length} excerpts
                      </span>
                    </div>

                    <p className="text-xs sm:text-sm text-[#4B5563] dark:text-[#F5F7FA] leading-relaxed whitespace-pre-wrap">
                      {queryResult.answer}
                    </p>

                    {queryResult.citations && queryResult.citations.length > 0 && (
                      <div className="pt-3 border-t border-[#E2E8F0] dark:border-[#354252] space-y-2">
                        <span className="text-[10.5px] font-semibold text-[#6B7280] dark:text-[#B1BDCA] uppercase tracking-wider font-mono">
                          Grounding Sources:
                        </span>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                          {queryResult.citations.map((c, cIdx) => (
                            <div
                              key={cIdx}
                              onClick={() => openFilePreview(c.source_file, c.source_file.split('/').pop() || c.source_file)}
                              className="p-3 rounded-xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-xs hover:border-blue-500/40 cursor-pointer transition-all shadow-2xs"
                            >
                              <div className="flex items-center justify-between mb-1">
                                <span className="font-bold text-blue-600 dark:text-blue-400 text-[11px] font-mono">
                                  [{c.index}] {c.source_file.split('/').pop()}
                                </span>
                                <span className="text-[10px] font-mono text-[#9CA3AF]">
                                  {(c.similarity * 100).toFixed(0)}% match
                                </span>
                              </div>
                              <span className="text-[10.5px] font-semibold text-[#4B5563] dark:text-[#B1BDCA] block mb-1">
                                {c.section_label}
                              </span>
                              <p className="text-[11px] text-[#6B7280] dark:text-[#B1BDCA] line-clamp-2 italic">
                                "{c.text}"
                              </p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Create Project Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs animate-in fade-in">
          <div className="bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-[#0D1117] dark:text-[#F5F7FA]">Create Knowledge Project</h3>
              <button onClick={() => setShowCreateModal(false)} className="text-[#9CA3AF] hover:text-[#0D1117] dark:hover:text-white transition-colors">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateProject} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  Project Name
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Q4 Strategy, Financial Modeling, Client X"
                  value={newProjectName}
                  onChange={e => setNewProjectName(e.target.value)}
                  className="w-full text-xs px-3 py-2 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] focus:border-blue-500 focus:outline-hidden text-[#0D1117] dark:text-[#F5F7FA]"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  Description (Optional)
                </label>
                <textarea
                  rows={3}
                  placeholder="Briefly describe the collection's focus or purpose..."
                  value={newProjectDesc}
                  onChange={e => setNewProjectDesc(e.target.value)}
                  className="w-full text-xs px-3 py-2 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] focus:border-blue-500 focus:outline-hidden text-[#0D1117] dark:text-[#F5F7FA] resize-none"
                />
              </div>

              <div className="flex items-center justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-3.5 py-1.5 rounded-xl text-xs font-semibold text-[#6B7280] dark:text-[#B1BDCA] hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating || !newProjectName.trim()}
                  className="px-4 py-1.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-black dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] dark:hover:bg-zinc-100 text-white disabled:opacity-40 transition-colors shadow-xs"
                >
                  {creating ? 'Creating...' : 'Create Project'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Link Item to Project Modal */}
      {showLinkModal && selectedProject && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs animate-in fade-in">
          <div className="bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-[#0D1117] dark:text-[#F5F7FA]">
                Link Item to {selectedProject.name}
              </h3>
              <button onClick={() => setShowLinkModal(false)} className="text-[#9CA3AF] hover:text-[#0D1117] dark:hover:text-white transition-colors">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleLinkItem} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  Item Type
                </label>
                <select
                  value={linkType}
                  onChange={e => setLinkType(e.target.value)}
                  className="w-full text-xs px-3 py-2 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA]"
                >
                  <option value="task">Task ID</option>
                  <option value="repository">Git Repository Path</option>
                  <option value="automation">Scheduled Automation ID</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  Item Identifier / Path
                </label>
                <input
                  type="text"
                  required
                  placeholder={linkType === 'task' ? 'e.g. 1, 2, or task ID' : 'e.g. . or /path/to/repo'}
                  value={linkId}
                  onChange={e => setLinkId(e.target.value)}
                  className="w-full text-xs px-3 py-2 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] font-mono"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#4B5563] dark:text-[#B1BDCA] mb-1">
                  Optional Friendly Title
                </label>
                <input
                  type="text"
                  placeholder="e.g. Core Engine Repository"
                  value={linkMetaTitle}
                  onChange={e => setLinkMetaTitle(e.target.value)}
                  className="w-full text-xs px-3 py-2 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA]"
                />
              </div>

              <div className="flex items-center justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowLinkModal(false)}
                  className="px-3.5 py-1.5 rounded-xl text-xs font-semibold text-[#6B7280] dark:text-[#B1BDCA] hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!linkId.trim()}
                  className="px-4 py-1.5 rounded-xl text-xs font-semibold bg-[#0D1117] hover:bg-black dark:bg-[#3B82F6] dark:hover:bg-[#2563EB] dark:text-white dark:shadow-[0_0_14px_rgba(59,130,246,0.35)] dark:hover:bg-zinc-100 text-white disabled:opacity-40 transition-colors shadow-xs"
                >
                  Link to Project
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
