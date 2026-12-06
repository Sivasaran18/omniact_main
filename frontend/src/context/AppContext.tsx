import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { api } from '../api/client';
import { AppView, Conversation, SystemStatus } from '../types';

interface FilePreviewState {
  isOpen: boolean;
  path: string;
  name: string;
}

interface AppContextType {
  currentView: AppView;
  setCurrentView: (view: AppView) => void;
  status: SystemStatus | null;
  conversations: Conversation[];
  activeConversationId: string | null;
  setActiveConversationId: (id: string | null) => void;
  statusModalOpen: boolean;
  setStatusModalOpen: (open: boolean) => void;
  filePreview: FilePreviewState;
  openFilePreview: (path: string, name?: string) => void;
  closeFilePreview: () => void;
  pendingPrompt: string | null;
  setPendingPrompt: (prompt: string | null) => void;
  refreshStatus: () => Promise<void>;
  refreshConversations: () => Promise<void>;
  createNewConversation: (title?: string) => Promise<string>;
  sendPromptToChat: (prompt: string) => void;
  splashVisible: boolean;
  setSplashVisible: (visible: boolean) => void;
  replaySplash: () => void;
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
  toggleSidebar: () => void;
}

const AppContext = createContext<AppContextType | undefined>(undefined);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [currentView, setCurrentView] = useState<AppView>('chat');
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [statusModalOpen, setStatusModalOpen] = useState(false);
  const [pendingPrompt, setPendingPrompt] = useState<string | null>(null);

  // Cinematic Splash State: The 3D cinematic sequence is now Room 01 of the Exhibition.
  // The workspace app starts immediately without an automatic loading screen.
  const [splashVisible, setSplashVisible] = useState<boolean>(false);

  const replaySplash = () => {
    if (typeof window !== 'undefined') {
      window.history.pushState({}, '', '/');
      window.dispatchEvent(new PopStateEvent('popstate'));
    }
  };

  const [sidebarOpen, setSidebarOpen] = useState(false);
  const toggleSidebar = () => setSidebarOpen(prev => !prev);

  const [filePreview, setFilePreview] = useState<FilePreviewState>({
    isOpen: false,
    path: '',
    name: '',
  });

  const refreshStatus = useCallback(async () => {
    try {
      const data = await api.getStatus();
      setStatus(data);
    } catch (err) {
      console.error('Failed to fetch status:', err);
    }
  }, []);

  const refreshConversations = useCallback(async () => {
    try {
      const data = await api.getConversations();
      setConversations(data.conversations || []);
      if (!activeConversationId && data.conversations && data.conversations.length > 0) {
        setActiveConversationId(data.conversations[0].id);
      }
    } catch (err) {
      console.error('Failed to fetch conversations:', err);
    }
  }, [activeConversationId]);

  const createNewConversation = useCallback(async (title?: string): Promise<string> => {
    try {
      const res = await api.createConversation(title || 'New Session');
      await refreshConversations();
      setActiveConversationId(res.id);
      setCurrentView('chat');
      return res.id;
    } catch (err) {
      console.error('Failed to create conversation:', err);
      return '';
    }
  }, [refreshConversations]);

  const openFilePreview = (path: string, name?: string) => {
    setFilePreview({
      isOpen: true,
      path,
      name: name || path.split('/').pop() || 'Document',
    });
  };

  const closeFilePreview = () => {
    setFilePreview({ isOpen: false, path: '', name: '' });
  };

  const sendPromptToChat = (prompt: string) => {
    setPendingPrompt(prompt);
    setCurrentView('chat');
  };

  useEffect(() => {
    refreshStatus();
    refreshConversations();

    const interval = setInterval(refreshStatus, 20000);
    return () => clearInterval(interval);
  }, [refreshStatus, refreshConversations]);

  return (
    <AppContext.Provider
      value={{
        currentView,
        setCurrentView,
        status,
        conversations,
        activeConversationId,
        setActiveConversationId,
        statusModalOpen,
        setStatusModalOpen,
        filePreview,
        openFilePreview,
        closeFilePreview,
        pendingPrompt,
        setPendingPrompt,
        refreshStatus,
        refreshConversations,
        createNewConversation,
        sendPromptToChat,
        splashVisible,
        setSplashVisible,
        replaySplash,
        sidebarOpen,
        setSidebarOpen,
        toggleSidebar,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) throw new Error('useApp must be used within an AppProvider');
  return context;
};
