import React, { useState, useEffect } from 'react';
import {
  BookOpen,
  Brain,
  Calendar,
  CalendarClock,
  CheckSquare,
  FileText,
  Globe,
  Mail,
  MessageSquare,
  Plus,
  Search,
  ShieldAlert,
  Trash2,
  Edit2,
  Check,
  X,
  Server,
  Play,
  Plug,
  Code2,
  Workflow,
  Activity,
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useApp } from '../context/AppContext';
import { AppView } from '../types';
import { api } from '../api/client';
import { OmniactLogo } from './brand/OmniactLogo';

interface NavItem {
  view: AppView;
  label: string;
  icon: React.FC<any>;
  badge?: number;
}

interface NavSection {
  title: string;
  items: NavItem[];
}

export const Sidebar: React.FC = () => {
  const {
    currentView,
    setCurrentView,
    conversations,
    activeConversationId,
    setActiveConversationId,
    createNewConversation,
    refreshConversations,
    status,
    setStatusModalOpen,
    replaySplash,
    sidebarOpen,
    setSidebarOpen,
  } = useApp();

  const [searchQuery, setSearchQuery] = useState('');
  const [editingConvId, setEditingConvId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState('');

  // Close drawer on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && sidebarOpen) {
        setSidebarOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [sidebarOpen, setSidebarOpen]);

  const navSections: NavSection[] = [
    {
      title: 'Workspace',
      items: [
        { view: 'chat', label: 'Agentic Chat', icon: MessageSquare },
        { view: 'knowledge', label: 'Projects & Knowledge', icon: BookOpen },
        { view: 'files', label: 'Documents & Files', icon: FileText },
        { view: 'tasks', label: 'Tasks & Goals', icon: CheckSquare },
        { view: 'calendar', label: 'Calendar Agenda', icon: Calendar },
      ],
    },
    {
      title: 'System Automation',
      items: [
        {
          view: 'automations',
          label: 'Automations',
          icon: CalendarClock,
          badge: status?.scheduler?.active_jobs && status.scheduler.active_jobs > 0 ? status.scheduler.active_jobs : undefined,
        },
        { view: 'studio', label: 'Workflow Studio', icon: Workflow },
        { view: 'developer', label: 'Developer Mode', icon: Code2 },
      ],
    },
    {
      title: 'Connected & Intelligence',
      items: [
        {
          view: 'connectors',
          label: 'Connected Apps',
          icon: Plug,
          badge: status?.connectors?.connected_count && status.connectors.connected_count > 0 ? status.connectors.connected_count : undefined,
        },
        { view: 'research', label: 'Web & Research', icon: Globe },
        { view: 'email', label: 'Gmail Workspace', icon: Mail },
        { view: 'performance', label: 'Agent Telemetry', icon: Activity },
      ],
    },
    {
      title: 'Administration',
      items: [
        {
          view: 'approvals',
          label: 'Security Center',
          icon: ShieldAlert,
          badge: status?.pending_approvals_count && status.pending_approvals_count > 0 ? status.pending_approvals_count : undefined,
        },
        { view: 'memory', label: 'Durable Memory', icon: Brain },
      ],
    },
  ];

  const filteredConversations = conversations.filter(c =>
    c.title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleStartRename = (e: React.MouseEvent, id: string, title: string) => {
    e.stopPropagation();
    setEditingConvId(id);
    setEditTitle(title);
  };

  const handleSaveRename = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!editTitle.trim()) return;
    try {
      await api.renameConversation(id, editTitle.trim());
      setEditingConvId(null);
      await refreshConversations();
    } catch (err) {
      console.error('Failed to rename conversation:', err);
    }
  };

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (confirm('Delete this conversation?')) {
      try {
        await api.deleteConversation(id);
        await refreshConversations();
        if (activeConversationId === id) {
          const remaining = conversations.filter(c => c.id !== id);
          if (remaining.length > 0) {
            setActiveConversationId(remaining[0].id);
          } else {
            createNewConversation();
          }
        }
      } catch (err) {
        console.error('Failed to delete conversation:', err);
      }
    }
  };

  const handleSelectView = (view: AppView) => {
    setCurrentView(view);
    setSidebarOpen(false);
  };

  const sidebarContent = (
    <div className="flex flex-col h-full w-72 bg-white dark:bg-[#161C24] border-r border-[#E2E8F0] dark:border-[#2D3748] select-none text-[#0D1117] dark:text-[#F8FAFC] shadow-2xl">
      {/* Brand Lockup & Drawer Close Button */}
      <div className="h-14 px-4 border-b border-[#E2E8F0] dark:border-[#2D3748] flex items-center justify-between flex-shrink-0 bg-white dark:bg-[#161C24]">
        <div
          onClick={() => {
            replaySplash();
            setSidebarOpen(false);
          }}
          title="Click to replay OMNIACT intro"
          className="flex items-center space-x-2.5 cursor-pointer group"
        >
          <OmniactLogo size="sm" className="group-hover:scale-105 transition-transform" />
          <div className="min-w-0">
            <div className="flex items-center space-x-1.5">
              <span className="font-bold text-sm tracking-[0.16em] text-[#0D1117] dark:text-[#F8FAFC]">
                OMNIACT
              </span>
              <span className="text-[8.5px] font-mono px-1 py-0.2 rounded bg-blue-500/10 text-blue-600 dark:text-[#719CF5] border border-blue-500/20 font-bold">
                OS
              </span>
            </div>
            <p className="text-[9.5px] text-[#475569] dark:text-[#8392A4] tracking-wider uppercase font-medium truncate">
              Spatial Intelligence
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-1">
          <button
            onClick={() => {
              replaySplash();
              setSidebarOpen(false);
            }}
            title="Replay cinematic intro"
            className="p-1.5 rounded-lg text-[#8C959F] hover:text-[#0D1117] dark:hover:text-[#F8FAFC] hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
          >
            <Play className="w-3 h-3" />
          </button>
          <button
            onClick={() => setSidebarOpen(false)}
            title="Close navigation (Esc)"
            className="p-1.5 rounded-lg text-[#8C959F] hover:text-[#0D1117] dark:hover:text-[#F8FAFC] hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Main Navigation Scroll Area */}
      <div className="flex-1 overflow-y-auto px-3 py-3 space-y-4">
        {navSections.map(section => (
          <div key={section.title} className="space-y-0.5">
            <h3 className="px-2 pb-1 text-[9.5px] font-semibold uppercase tracking-[0.14em] text-[#8C959F] dark:text-[#8392A4]">
              {section.title}
            </h3>
            {section.items.map(item => {
              const Icon = item.icon;
              const isActive = currentView === item.view;
              return (
                <button
                  key={item.view}
                  onClick={() => handleSelectView(item.view)}
                  className={`w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all duration-150 relative ${
                    isActive
                      ? 'bg-[#F1F5F9] dark:bg-[#222B37] text-[#0D1117] dark:text-[#F8FAFC] font-semibold border border-[#E2E8F0] dark:border-[#333F4E] shadow-2xs'
                      : 'text-[#475569] dark:text-[#B1BDCA] hover:bg-[#F1F5F9] dark:hover:bg-[#1B222B] hover:text-[#0D1117] dark:hover:text-[#F8FAFC]'
                  }`}
                >
                  {isActive && (
                    <span className="absolute left-0 top-1.5 bottom-1.5 w-1 bg-[#2563EB] dark:bg-[#719CF5] rounded-r-full dark:shadow-[0_0_8px_rgba(113,156,245,0.7)]" />
                  )}
                  <div className="flex items-center space-x-2.5 truncate pl-1">
                    <Icon
                      className={`w-3.5 h-3.5 flex-shrink-0 stroke-[1.75] ${
                        isActive ? 'text-[#2563EB] dark:text-[#719CF5]' : 'text-[#8C959F] dark:text-[#8392A4]'
                      }`}
                    />
                    <span className="truncate">{item.label}</span>
                  </div>
                  {item.badge !== undefined && (
                    <span className="px-1.5 py-0.2 rounded-full text-[9.5px] font-mono font-bold bg-[#F1F5F9] dark:bg-[#1B222B] text-[#2563EB] dark:text-[#719CF5] border border-[#E2E8F0] dark:border-[#354252] flex-shrink-0">
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        ))}

        {/* Sessions Section */}
        <div className="pt-2 border-t border-[#E2E8F0] dark:border-[#2D3748] space-y-1">
          <div className="px-2 py-1 flex items-center justify-between">
            <span className="text-[9.5px] font-semibold uppercase tracking-[0.12em] text-[#8C959F] dark:text-[#8392A4]">
              Active Sessions
            </span>
            <button
              onClick={() => {
                createNewConversation();
                if (currentView !== 'chat') setCurrentView('chat');
                setSidebarOpen(false);
              }}
              title="New Session"
              className="p-1 rounded text-[#475569] hover:text-[#2563EB] dark:hover:text-[#719CF5] hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
            >
              <Plus className="w-3.5 h-3.5 stroke-[2]" />
            </button>
          </div>

          {/* Search Input */}
          <div className="px-1 py-1">
            <div className="relative">
              <Search className="w-3 h-3 absolute left-2.5 top-2.5 text-[#8C959F] dark:text-[#8392A4]" />
              <input
                type="text"
                placeholder="Search sessions..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                className="w-full text-xs pl-7 pr-2.5 py-1.5 rounded-lg bg-white dark:bg-[#1B222B] border border-[#E2E8F0] dark:border-[#354252] focus:border-[#2563EB] dark:focus:border-[#719CF5] text-[#0D1117] dark:text-[#F8FAFC] placeholder-[#8C959F] dark:placeholder-[#8392A4] focus:outline-none transition-all"
              />
            </div>
          </div>

          {/* Conversation List */}
          <div className="space-y-0.5 max-h-44 overflow-y-auto">
            {filteredConversations.length === 0 ? (
              <div className="text-center py-4 px-2">
                <p className="text-[11px] text-[#8C959F] dark:text-[#8392A4]">No matching sessions</p>
              </div>
            ) : (
              filteredConversations.map(conv => {
                const isSelected = activeConversationId === conv.id && currentView === 'chat';
                const isEditing = editingConvId === conv.id;

                return (
                  <div
                    key={conv.id}
                    onClick={() => {
                      setActiveConversationId(conv.id);
                      if (currentView !== 'chat') setCurrentView('chat');
                      setSidebarOpen(false);
                    }}
                    className={`group relative flex items-center justify-between px-2.5 py-1.5 rounded-lg text-xs cursor-pointer transition-all ${
                      isSelected
                        ? 'bg-[#F1F5F9] dark:bg-[#222B37] text-[#0D1117] dark:text-[#F8FAFC] font-medium border border-[#E2E8F0] dark:border-[#333F4E]'
                        : 'text-[#475569] dark:text-[#B1BDCA] hover:bg-[#F1F5F9] dark:hover:bg-[#1B222B] hover:text-[#0D1117] dark:hover:text-[#F8FAFC]'
                    }`}
                  >
                    {isEditing ? (
                      <div className="flex items-center space-x-1 w-full" onClick={e => e.stopPropagation()}>
                        <input
                          type="text"
                          value={editTitle}
                          onChange={e => setEditTitle(e.target.value)}
                          onKeyDown={e => {
                            if (e.key === 'Enter') handleSaveRename(e as any, conv.id);
                            if (e.key === 'Escape') setEditingConvId(null);
                          }}
                          autoFocus
                          className="flex-1 bg-white dark:bg-[#1B222B] border border-[#2563EB] dark:border-[#719CF5] rounded px-1.5 py-0.5 text-xs text-[#0D1117] dark:text-[#F8FAFC] focus:outline-none"
                        />
                        <button
                          onClick={e => handleSaveRename(e, conv.id)}
                          className="p-1 hover:text-[#2563EB] dark:hover:text-[#719CF5] text-[#8C959F]"
                        >
                          <Check className="w-3 h-3" />
                        </button>
                        <button
                          onClick={() => setEditingConvId(null)}
                          className="p-1 hover:text-rose-500 text-[#8C959F]"
                        >
                          <X className="w-3 h-3" />
                        </button>
                      </div>
                    ) : (
                      <>
                        <span className="truncate flex-1 pr-2">{conv.title}</span>
                        <div className="opacity-0 group-hover:opacity-100 flex items-center space-x-0.5 transition-opacity">
                          <button
                            onClick={e => handleStartRename(e, conv.id, conv.title)}
                            title="Rename"
                            className="p-1 rounded text-[#475569] hover:text-[#0D1117] dark:hover:text-white hover:bg-black/5 dark:hover:bg-white/10"
                          >
                            <Edit2 className="w-2.5 h-2.5" />
                          </button>
                          <button
                            onClick={e => handleDelete(e, conv.id)}
                            title="Delete"
                            className="p-1 rounded text-[#475569] hover:text-rose-600 hover:bg-black/5 dark:hover:bg-white/10"
                          >
                            <Trash2 className="w-2.5 h-2.5" />
                          </button>
                        </div>
                      </>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>

      {/* System Status Footer */}
      <div className="p-3 border-t border-[#E2E8F0] dark:border-[#2D3748] bg-white dark:bg-[#161C24] flex-shrink-0">
        <button
          onClick={() => {
            setStatusModalOpen(true);
            setSidebarOpen(false);
          }}
          className="w-full flex items-center justify-between px-2.5 py-2 rounded-xl bg-[#F8FAFC] dark:bg-[#1E252F] border border-[#E2E8F0] dark:border-[#333F4E] text-[#475569] dark:text-[#B1BDCA] hover:border-[#2563EB]/40 dark:hover:border-[#719CF5]/60 transition-all text-xs shadow-2xs"
        >
          <div className="flex items-center space-x-2 min-w-0">
            <span
              className={`w-2 h-2 rounded-full flex-shrink-0 ${
                status?.ollama?.connected
                  ? 'bg-emerald-500 dark:bg-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.5)]'
                  : 'bg-rose-500'
              }`}
            />
            <div className="text-left truncate">
              <p className="font-semibold text-[11px] font-mono text-[#0D1117] dark:text-[#F8FAFC] truncate">
                {status?.ollama?.model || 'qwen3:8b'}
              </p>
              <p className="text-[9.5px] text-[#8C959F] dark:text-[#8392A4] truncate">
                {status?.ollama?.connected
                  ? 'Neural Engine Online'
                  : (status?.ollama?.state?.includes('proxy') ? 'Ollama Proxy Issue' : 'Ollama Offline')}
              </p>
            </div>
          </div>
          <Server className="w-3.5 h-3.5 text-[#8C959F] dark:text-[#8392A4] flex-shrink-0" />
        </button>
      </div>
    </div>
  );

  return (
    <AnimatePresence>
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex">
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.15 }}
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
          />

          {/* Sliding Drawer */}
          <motion.div
            initial={{ x: -320 }}
            animate={{ x: 0 }}
            exit={{ x: -320 }}
            transition={{ type: 'spring', damping: 26, stiffness: 320 }}
            className="relative z-50 flex h-full"
          >
            {sidebarContent}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
};
