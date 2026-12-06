import React, { useState, useEffect } from 'react';
import {
  Workflow,
  Plus,
  Play,
  Save,
  Trash2,
  CheckCircle2,
  XCircle,
  Clock,
  ShieldCheck,
  ChevronRight,
  ChevronDown,
  Layers,
  Sparkles,
  Bot,
  Wrench,
  UserCheck,
  Send,
  RefreshCw,
  FolderOpen,
  ShieldAlert,
  FileText,
  Download,
  ExternalLink,
} from 'lucide-react';
import { WorkflowTemplate, WorkflowTemplateNode } from '../../types';
import { api } from '../../api/client';
import { ProofOfWorkBadge } from '../chat/ProofOfWorkBadge';

const NODE_TYPES: { type: WorkflowTemplateNode['type']; label: string; icon: any; color: string; desc: string }[] = [
  { type: 'agent_reasoning', label: 'AI Reasoning Step', icon: Bot, color: 'text-indigo-600 dark:text-indigo-400 bg-indigo-500/10 border-indigo-500/20', desc: 'Analyzes inputs and formulates structured strategy' },
  { type: 'tool_call', label: 'Tool Execution', icon: Wrench, color: 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 border-emerald-500/20', desc: 'Invokes real tools (search, files, tests, connectors)' },
  { type: 'condition', label: 'Conditional Logic', icon: Clock, color: 'text-amber-600 dark:text-amber-400 bg-amber-500/10 border-amber-500/20', desc: 'Evaluates parameters and routes flow' },
  { type: 'approval_gate', label: 'Human Approval Gate', icon: UserCheck, color: 'text-rose-600 dark:text-rose-400 bg-rose-500/10 border-rose-500/20', desc: 'Pauses workflow until confirmed by user' },
  { type: 'output', label: 'Final Deliverable', icon: Send, color: 'text-sky-600 dark:text-sky-400 bg-sky-500/10 border-sky-500/20', desc: 'Exports presentation, spreadsheet or sends update' },
];

export const WorkflowStudioView: React.FC = () => {
  const [templates, setTemplates] = useState<WorkflowTemplate[]>([]);
  const [activeTemplateId, setActiveTemplateId] = useState<string | null>(null);
  const [title, setTitle] = useState('New Custom Workflow');
  const [description, setDescription] = useState('Automates complex multi-step analysis and reporting.');
  const [triggerType, setTriggerType] = useState<'manual' | 'schedule' | 'file_upload'>('manual');
  const [nodes, setNodes] = useState<WorkflowTemplateNode[]>([
    {
      id: 'step_1',
      type: 'agent_reasoning',
      name: 'Analyze User Topic',
      parameters: { prompt: 'Synthesize key insights for {{inputs.topic}} and identify 3 high-impact action items.' },
      requires_approval: false,
    },
    {
      id: 'step_2',
      type: 'tool_call',
      name: 'Research Online & Generate Document',
      tool_name: 'create_document',
      parameters: { title: 'Executive Brief - {{inputs.topic}}' },
      requires_approval: false,
    },
    {
      id: 'step_3',
      type: 'approval_gate',
      name: 'Executive Review',
      parameters: { description: 'Require user confirmation before dispatching or publishing' },
      requires_approval: true,
    },
    {
      id: 'step_4',
      type: 'output',
      name: 'Deliverable Output',
      parameters: { description: 'Final PDF deliverable stored in workspace' },
      requires_approval: false,
    }
  ]);

  const [inputVariables, setInputVariables] = useState<Record<string, string>>({
    topic: 'Next-Gen Autonomous Agent Architectures'
  });

  const [isLoading, setIsLoading] = useState(false);
  const [isExecuting, setIsExecuting] = useState(false);
  const [executionResult, setExecutionResult] = useState<any>(null);
  const [notification, setNotification] = useState<{ type: 'success' | 'error' | 'info'; message: string } | null>(null);

  const fetchTemplates = async () => {
    setIsLoading(true);
    try {
      const res = await api.listStudioTemplates();
      if (res && res.templates) {
        setTemplates(res.templates);
      }
    } catch (err) {
      console.error('Failed to list workflow templates:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchTemplates();
  }, []);

  const handleSelectTemplate = (tmpl: WorkflowTemplate) => {
    setActiveTemplateId(tmpl.id);
    setTitle(tmpl.title);
    setDescription(tmpl.description || '');
    setTriggerType(tmpl.trigger_type || 'manual');
    setNodes(tmpl.nodes || []);
    setExecutionResult(null);
  };

  const handleAddNode = (type: WorkflowTemplateNode['type']) => {
    const newId = `step_${nodes.length + 1}`;
    const def = NODE_TYPES.find(n => n.type === type);
    const newNode: WorkflowTemplateNode = {
      id: newId,
      type,
      name: def?.label || `New Step`,
      parameters: {},
      requires_approval: type === 'approval_gate',
    };
    if (type === 'agent_reasoning') {
      newNode.parameters = { prompt: 'Analyze inputs and draft action items.' };
    }
    if (type === 'tool_call') {
      newNode.tool_name = 'search_web';
      newNode.parameters = { query: '{{inputs.topic}}' };
    }
    setNodes(prev => [...prev, newNode]);
  };

  const handleUpdateNode = (index: number, updates: Partial<WorkflowTemplateNode>) => {
    setNodes(prev => {
      const copy = [...prev];
      copy[index] = { ...copy[index], ...updates };
      return copy;
    });
  };

  const handleRemoveNode = (index: number) => {
    setNodes(prev => prev.filter((_, i) => i !== index));
  };

  const handleMoveNode = (index: number, direction: 'up' | 'down') => {
    const target = direction === 'up' ? index - 1 : index + 1;
    if (target < 0 || target >= nodes.length) return;
    setNodes(prev => {
      const copy = [...prev];
      const temp = copy[index];
      copy[index] = copy[target];
      copy[target] = temp;
      return copy;
    });
  };

  const handleSaveTemplate = async () => {
    if (!title.trim()) {
      setNotification({ type: 'error', message: 'Please provide a title for the workflow.' });
      return;
    }
    try {
      const payload: Partial<WorkflowTemplate> = {
        id: activeTemplateId || undefined,
        title: title.trim(),
        description: description.trim(),
        trigger_type: triggerType,
        nodes: nodes,
        variables: Object.keys(inputVariables)
      };
      const res = await api.saveStudioTemplate(payload);
      setNotification({ type: 'success', message: 'Workflow template saved successfully!' });
      if (res && res.template && res.template.id) {
        setActiveTemplateId(res.template.id);
      }
      await fetchTemplates();
    } catch (err: any) {
      setNotification({ type: 'error', message: `Save error: ${err.message}` });
    }
  };

  const handleDeleteTemplate = async (templateId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.deleteStudioTemplate(templateId);
      if (activeTemplateId === templateId) {
        setActiveTemplateId(null);
      }
      setNotification({ type: 'info', message: 'Template removed.' });
      await fetchTemplates();
    } catch (err: any) {
      setNotification({ type: 'error', message: `Delete error: ${err.message}` });
    }
  };

  const handleExecuteWorkflow = async () => {
    if (!activeTemplateId) {
      await handleSaveTemplate();
    }
    const currentId = activeTemplateId;
    if (!currentId) return;

    setIsExecuting(true);
    setExecutionResult(null);
    setNotification(null);
    try {
      const res = await api.executeStudioTemplate(currentId, inputVariables);
      setExecutionResult(res);
      if (res.status === 'pending_approval') {
        setNotification({
          type: 'info',
          message: `Workflow paused at Human Approval Gate: ${res.paused_at_step || res.paused_at_node}. User authorization required.`,
        });
      } else if (res.ok) {
        setNotification({
          type: 'success',
          message: `Workflow completed successfully with ${res.steps_executed || 0} steps executed!`,
        });
      }
    } catch (err: any) {
      setExecutionResult({
        ok: false,
        error: err.message,
        status: 'failed'
      });
      setNotification({ type: 'error', message: `Execution failed: ${err.message}` });
    } finally {
      setIsExecuting(false);
    }
  };

  const handleResumeWorkflow = async (approved: boolean) => {
    if (!executionResult?.run_id) return;
    setIsExecuting(true);
    try {
      const res = await api.resumeStudioWorkflow(executionResult.run_id, approved);
      setExecutionResult(res);
      setNotification({
        type: res.ok ? (res.status === 'completed' ? 'success' : 'info') : 'error',
        message: res.message || (approved ? 'Workflow resumed and completed!' : 'Workflow execution cancelled.'),
      });
    } catch (err: any) {
      setNotification({ type: 'error', message: `Resume error: ${err.message}` });
    } finally {
      setIsExecuting(false);
    }
  };

  return (
    <div className="flex h-full bg-[#F8FAFC] dark:bg-[#1B222B] overflow-hidden">
      {/* Left Sidebar: Template Library & Node Palette */}
      <div className="w-80 border-r border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] flex flex-col h-full flex-shrink-0">
        <div className="p-4 border-b border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between">
          <div className="flex items-center space-x-2.5">
            <div className="w-7 h-7 rounded-lg bg-blue-500/10 text-blue-600 dark:text-blue-400 flex items-center justify-center">
              <Workflow className="w-4 h-4" />
            </div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#0D1117] dark:text-[#F5F7FA]">
              Workflow Studio
            </h3>
          </div>
          <button
            onClick={() => {
              setActiveTemplateId(null);
              setTitle('New Custom Workflow');
              setDescription('');
              setNodes([]);
              setExecutionResult(null);
            }}
            className="p-1.5 rounded-lg text-[#6B7280] dark:text-[#B1BDCA] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] transition-colors"
            title="Create new workflow"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>

        {/* Templates List */}
        <div className="flex-1 overflow-y-auto p-3 space-y-2">
          <div className="text-[10px] font-semibold text-[#9CA3AF] uppercase tracking-wider px-1 font-mono">
            Saved Templates ({templates.length})
          </div>

          {templates.map(tmpl => (
            <div
              key={tmpl.id}
              onClick={() => handleSelectTemplate(tmpl)}
              className={`p-3 rounded-xl border text-xs cursor-pointer transition-all flex items-center justify-between group ${
                activeTemplateId === tmpl.id
                  ? 'bg-blue-500/10 border-blue-500/30 text-blue-900 dark:text-blue-300 shadow-2xs'
                  : 'bg-[#F8FAFC] dark:bg-[#242D38] border-[#E2E8F0] dark:border-[#354252] text-[#4B5563] dark:text-[#B1BDCA] hover:border-[#D1D5DB] dark:hover:border-[#374151]'
              }`}
            >
              <div className="truncate pr-2">
                <div className="font-semibold truncate text-[#0D1117] dark:text-[#F5F7FA]">{tmpl.title}</div>
                <div className="text-[10px] text-[#6B7280] dark:text-[#B1BDCA] mt-0.5 truncate font-mono">
                  {tmpl.nodes?.length || 0} steps • {tmpl.trigger_type || 'manual'}
                </div>
              </div>

              <button
                onClick={e => handleDeleteTemplate(tmpl.id, e)}
                className="opacity-0 group-hover:opacity-100 p-1 text-[#9CA3AF] hover:text-rose-600 transition-colors"
                title="Delete template"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>

        {/* Node Palette Add Section */}
        <div className="p-3 border-t border-[#E2E8F0] dark:border-[#354252] bg-[#F8FAFC] dark:bg-[#242D38]">
          <div className="text-[10px] font-semibold text-[#6B7280] dark:text-[#B1BDCA] mb-2 uppercase tracking-wider font-mono">
            Add Step to Flow
          </div>
          <div className="grid grid-cols-1 gap-1.5">
            {NODE_TYPES.map(n => {
              const Icon = n.icon;
              return (
                <button
                  key={n.type}
                  onClick={() => handleAddNode(n.type)}
                  className="flex items-center space-x-2 px-2.5 py-2 rounded-xl border border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] text-left hover:border-blue-400 dark:hover:border-blue-500 transition-all group text-xs shadow-2xs"
                >
                  <Icon className="w-3.5 h-3.5 text-[#6B7280] dark:text-[#B1BDCA] group-hover:text-blue-600 dark:group-hover:text-blue-400" />
                  <span className="font-medium text-[#0D1117] dark:text-[#F5F7FA] group-hover:text-blue-600 dark:group-hover:text-blue-400">
                    + {n.label}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Main Flow Editor & Canvas */}
      <div className="flex-1 flex flex-col h-full overflow-hidden">
        {/* Editor Top Bar */}
        <div className="px-6 py-3.5 border-b border-[#E2E8F0] dark:border-[#354252] bg-white dark:bg-[#242D38] flex items-center justify-between flex-shrink-0">
          <div className="flex-1 max-w-xl mr-4">
            <input
              type="text"
              value={title}
              onChange={e => setTitle(e.target.value)}
              placeholder="Workflow Title..."
              className="w-full text-base font-bold bg-transparent border-0 border-b border-transparent hover:border-[#E2E8F0] dark:hover:border-[#232630] focus:border-blue-500 text-[#0D1117] dark:text-[#F5F7FA] px-0 py-0.5 focus:outline-hidden"
            />
            <input
              type="text"
              value={description}
              onChange={e => setDescription(e.target.value)}
              placeholder="Brief description of what this autonomous workflow achieves..."
              className="w-full text-xs text-[#6B7280] dark:text-[#B1BDCA] bg-transparent border-0 px-0 py-0.5 focus:outline-hidden"
            />
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={handleSaveTemplate}
              className="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[#F1F5F9] hover:bg-[#F1F5F9] dark:bg-[#2E3A48] dark:hover:bg-[#232630] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] flex items-center space-x-1.5 transition-colors shadow-2xs"
            >
              <Save className="w-3.5 h-3.5" />
              <span>Save Workflow</span>
            </button>

            <button
              onClick={handleExecuteWorkflow}
              disabled={isExecuting || nodes.length === 0}
              className="px-4 py-1.5 rounded-xl text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 text-white shadow-xs flex items-center space-x-1.5 transition-colors disabled:opacity-50"
            >
              {isExecuting ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5 fill-current" />}
              <span>{isExecuting ? 'Running...' : 'Run Workflow'}</span>
            </button>
          </div>
        </div>

        {/* Canvas Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {/* Notification Banner */}
          {notification && (
            <div
              className={`p-3.5 rounded-2xl border text-xs flex items-center justify-between ${
                notification.type === 'success'
                  ? 'bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 border-emerald-500/20'
                  : notification.type === 'error'
                  ? 'bg-rose-500/10 text-rose-800 dark:text-rose-300 border-rose-500/20'
                  : 'bg-amber-500/10 text-amber-800 dark:text-amber-300 border-amber-500/20'
              }`}
            >
              <div className="flex items-center space-x-2">
                {notification.type === 'success' && <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />}
                {notification.type === 'error' && <XCircle className="w-4 h-4 text-rose-600 shrink-0" />}
                {notification.type === 'info' && <ShieldAlert className="w-4 h-4 text-amber-600 shrink-0" />}
                <span>{notification.message}</span>
              </div>
              <button
                onClick={() => setNotification(null)}
                className="font-bold ml-2 opacity-70 hover:opacity-100"
              >
                ✕
              </button>
            </div>
          )}

          {/* Runtime Input Variables Inspector */}
          <div className="p-4 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle flex items-center justify-between text-xs">
            <div className="flex items-center space-x-2">
              <span className="font-semibold text-[#4B5563] dark:text-[#B1BDCA]">Input Variables:</span>
              <span className="text-[#9CA3AF] text-[11px]">
                Templated as <code className="font-mono bg-[#F1F5F9] dark:bg-[#2E3A48] px-1.5 py-0.5 rounded-md border border-[#E2E8F0] dark:border-[#354252]">{'{{inputs.key}}'}</code>
              </span>
            </div>

            <div className="flex items-center space-x-2">
              <span className="font-mono text-[#6B7280] dark:text-[#B1BDCA] text-[11px]">topic =</span>
              <input
                type="text"
                value={inputVariables['topic'] || ''}
                onChange={e => setInputVariables({ ...inputVariables, topic: e.target.value })}
                className="px-3 py-1.5 rounded-xl text-xs font-mono bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] w-64 focus:outline-hidden focus:ring-1 focus:ring-blue-500"
              />
            </div>
          </div>

          {/* Step Sequence Flow */}
          <div className="space-y-3">
            {nodes.map((node, idx) => {
              const def = NODE_TYPES.find(n => n.type === node.type);
              const Icon = def?.icon || Layers;

              return (
                <div
                  key={node.id || idx}
                  className="p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-3 relative group hover:border-[#D1D5DB] dark:hover:border-[#374151] transition-all"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2.5">
                      <div className="w-6 h-6 rounded-lg bg-[#F1F5F9] dark:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252] flex items-center justify-center font-bold text-[11px] text-[#6B7280] dark:text-[#B1BDCA] font-mono">
                        {idx + 1}
                      </div>

                      <div className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border flex items-center space-x-1 ${def?.color}`}>
                        <Icon className="w-3 h-3" />
                        <span>{def?.label}</span>
                      </div>

                      <input
                        type="text"
                        value={node.name}
                        onChange={e => handleUpdateNode(idx, { name: e.target.value })}
                        className="font-semibold text-xs text-[#0D1117] dark:text-[#F5F7FA] bg-transparent border-0 focus:outline-hidden focus:ring-1 focus:ring-blue-500 rounded-lg px-1.5 py-0.5"
                      />
                    </div>

                    <div className="flex items-center space-x-1">
                      <button
                        onClick={() => handleMoveNode(idx, 'up')}
                        disabled={idx === 0}
                        className="px-2 py-1 rounded-lg text-[#9CA3AF] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] disabled:opacity-30 transition-colors"
                      >
                        ▲
                      </button>
                      <button
                        onClick={() => handleMoveNode(idx, 'down')}
                        disabled={idx === nodes.length - 1}
                        className="px-2 py-1 rounded-lg text-[#9CA3AF] hover:text-[#0D1117] dark:hover:text-white hover:bg-[#F1F5F9] dark:hover:bg-[#1A1D24] disabled:opacity-30 transition-colors"
                      >
                        ▼
                      </button>
                      <button
                        onClick={() => handleRemoveNode(idx)}
                        className="p-1 rounded-lg text-[#9CA3AF] hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30 transition-colors"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>

                  {/* Node Specific Controls */}
                  {node.type === 'agent_reasoning' && (
                    <div className="mt-2">
                      <label className="block text-[11px] font-medium text-[#6B7280] dark:text-[#B1BDCA] mb-1">
                        Reasoning Instruction / Prompt
                      </label>
                      <textarea
                        rows={2}
                        value={node.parameters?.prompt || ''}
                        onChange={e => handleUpdateNode(idx, { parameters: { ...node.parameters, prompt: e.target.value } })}
                        className="w-full p-2.5 rounded-xl text-xs font-mono bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                      />
                    </div>
                  )}

                  {node.type === 'tool_call' && (
                    <div className="grid grid-cols-2 gap-3 mt-2">
                      <div>
                        <label className="block text-[11px] font-medium text-[#6B7280] dark:text-[#B1BDCA] mb-1">
                          Tool Name
                        </label>
                        <input
                          type="text"
                          value={node.tool_name || ''}
                          onChange={e => handleUpdateNode(idx, { tool_name: e.target.value })}
                          className="w-full px-2.5 py-1.5 rounded-xl text-xs font-mono bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] font-medium text-[#6B7280] dark:text-[#B1BDCA] mb-1">
                          Parameters (JSON)
                        </label>
                        <input
                          type="text"
                          value={JSON.stringify(node.parameters || {})}
                          onChange={e => {
                            try {
                              const parsed = JSON.parse(e.target.value);
                              handleUpdateNode(idx, { parameters: parsed });
                            } catch (_) {}
                          }}
                          className="w-full px-2.5 py-1.5 rounded-xl text-xs font-mono bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] text-[#0D1117] dark:text-[#F5F7FA] focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                        />
                      </div>
                    </div>
                  )}

                  {node.type === 'approval_gate' && (
                    <div className="mt-1 text-xs text-rose-600 dark:text-rose-400 bg-rose-500/10 p-2.5 rounded-xl border border-rose-500/20 flex items-center space-x-2">
                      <UserCheck className="w-4 h-4 shrink-0" />
                      <span>Approval Gate: Workflow execution requires explicit user authorization before continuing past this step.</span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Execution Result Drawer */}
          {executionResult && (
            <div className="mt-6 p-5 rounded-2xl bg-white dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] shadow-subtle space-y-3.5">
              <div className="flex items-center justify-between pb-3 border-b border-[#E2E8F0] dark:border-[#354252]">
                <div className="flex items-center space-x-2">
                  {executionResult.status === 'completed' ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  ) : executionResult.status === 'pending_approval' ? (
                    <ShieldAlert className="w-4 h-4 text-amber-600" />
                  ) : (
                    <XCircle className="w-4 h-4 text-rose-600" />
                  )}
                  <span className="text-xs font-bold text-[#0D1117] dark:text-[#F5F7FA]">
                    Workflow Run: {executionResult.run_id || 'Active Execution'}
                  </span>
                </div>

                <span
                  className={`text-[11px] px-2.5 py-0.5 rounded-full font-mono font-semibold ${
                    executionResult.status === 'completed'
                      ? 'bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 border border-emerald-500/20'
                      : executionResult.status === 'pending_approval'
                      ? 'bg-amber-500/10 text-amber-800 dark:text-amber-300 border border-amber-500/20 animate-pulse'
                      : 'bg-rose-500/10 text-rose-800 dark:text-rose-300 border border-rose-500/20'
                  }`}
                >
                  Status: {executionResult.status || 'running'}
                </span>
              </div>

              {/* Approval Gate Action Card */}
              {executionResult.status === 'pending_approval' && (
                <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/20 space-y-2.5 text-xs">
                  <div className="flex items-start space-x-2.5">
                    <ShieldAlert className="w-4 h-4 text-amber-600 mt-0.5 shrink-0" />
                    <div>
                      <div className="font-bold text-amber-900 dark:text-amber-200">
                        Human Approval Gate: {executionResult.paused_at_step || executionResult.paused_at_node}
                      </div>
                      <p className="text-[11.5px] text-amber-800/90 dark:text-amber-300 mt-0.5">
                        Workflow is paused. Consequential actions require explicit human authorization before continuing.
                      </p>
                      {executionResult.proposal_id && (
                        <div className="text-[10px] font-mono text-amber-700/80 dark:text-amber-400 mt-1">
                          Proposal ID: {executionResult.proposal_id}
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center space-x-2 pt-1">
                    <button
                      onClick={() => handleResumeWorkflow(true)}
                      disabled={isExecuting}
                      className="px-4 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs shadow-xs flex items-center space-x-1.5 transition-colors"
                    >
                      {isExecuting ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
                      <span>Authorize &amp; Continue</span>
                    </button>
                    <button
                      onClick={() => handleResumeWorkflow(false)}
                      disabled={isExecuting}
                      className="px-3 py-1.5 rounded-xl text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30 text-xs font-semibold transition-colors"
                    >
                      Reject &amp; Cancel
                    </button>
                  </div>
                </div>
              )}

              {/* Executed Steps Progress */}
              {executionResult.executed_steps && executionResult.executed_steps.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-[10px] font-semibold text-[#6B7280] dark:text-[#B1BDCA] uppercase tracking-wider font-mono">
                    Executed Steps ({executionResult.executed_steps.length})
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {executionResult.executed_steps.map((st: string, sIdx: number) => (
                      <span
                        key={sIdx}
                        className="px-2 py-0.5 rounded-md text-[10.5px] font-mono bg-[#F1F5F9] dark:bg-[#2E3A48] text-[#4B5563] dark:text-[#B1BDCA] border border-[#E2E8F0] dark:border-[#354252]"
                      >
                        ✓ {st}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Deliverable Artifacts */}
              {executionResult.artifacts && executionResult.artifacts.length > 0 && (
                <div className="space-y-2 pt-2 border-t border-[#E2E8F0] dark:border-[#354252]">
                  <div className="text-[10px] font-semibold text-[#6B7280] dark:text-[#B1BDCA] uppercase tracking-wider flex items-center space-x-1.5 font-mono">
                    <FileText className="w-3.5 h-3.5 text-blue-500" />
                    <span>Generated Deliverables ({executionResult.artifacts.length})</span>
                  </div>

                  <div className="space-y-1.5">
                    {executionResult.artifacts.map((art: any, aIdx: number) => (
                      <div
                        key={aIdx}
                        className="p-3 rounded-xl bg-[#F8FAFC] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] flex items-center justify-between text-xs font-mono"
                      >
                        <div className="flex items-center space-x-2 truncate mr-3">
                          <FileText className="w-4 h-4 text-blue-600 shrink-0" />
                          <span className="font-semibold text-[#0D1117] dark:text-[#F5F7FA] truncate">
                            {art.name || art.filename}
                          </span>
                          {art.size && (
                            <span className="text-[10px] text-[#9CA3AF]">
                              ({art.size > 1024 ? `${(art.size / 1024).toFixed(1)} KB` : `${art.size} B`})
                            </span>
                          )}
                        </div>

                        {art.download_url && (
                          <a
                            href={art.download_url}
                            target="_blank"
                            rel="noreferrer"
                            className="px-3 py-1 rounded-lg bg-[#0D1117] hover:bg-black dark:bg-white dark:hover:bg-zinc-100 text-white dark:text-[#0D1117] font-sans text-[11px] font-semibold flex items-center space-x-1 shrink-0 transition-colors shadow-xs"
                          >
                            <Download className="w-3 h-3" />
                            <span>Download</span>
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Proof of Work Telemetry */}
              {executionResult.proof_of_work && (
                <div className="pt-2 border-t border-[#E2E8F0] dark:border-[#354252]">
                  <ProofOfWorkBadge record={executionResult.proof_of_work} />
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
