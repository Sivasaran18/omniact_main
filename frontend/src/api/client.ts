import {
  ApprovalItem,
  AutonomousLiveModeStatus,
  CalendarItem,
  Conversation,
  ChatMessage,
  EmailItem,
  JobExecution,
  KnowledgeDocument,
  KnowledgeProject,
  MemoryItem,
  RagAnswer,
  ScheduledJob,
  SearchResultItem,
  SystemStatus,
  TaskItem,
  UploadResult,
  WorkspaceFile,
  VoiceInfo,
  TranscriptionResult,
  VisionAnalysisResult,
  OCRScanResult,
  ConnectorItem,
  ConnectorAuditLog,
  ConnectorConnectPayload,
  ConnectorTestResult,
  ProofOfWorkRecord,
  ActionProposal,
  WorkflowRun,
  WorkflowCheckpoint,
  ProactiveRecommendation,
  DailyBriefing,
  WorkflowTemplate,
  PerformanceSummary,
  UnifiedProjectItem,
} from '../types';

const BASE_URL = '';

let cachedSessionToken: string | null = sessionStorage.getItem('omniact_session_token');

export async function getSessionToken(): Promise<string> {
  if (cachedSessionToken) return cachedSessionToken;
  try {
    const res = await fetch(`${BASE_URL}/api/auth/session`);
    if (res.ok) {
      const data = await res.json();
      if (data.token) {
        cachedSessionToken = data.token;
        sessionStorage.setItem('omniact_session_token', data.token);
        return data.token;
      }
    }
  } catch (err) {
    console.warn('Could not acquire session token:', err);
  }
  return '';
}

// Prefetch session token immediately on import
getSessionToken();

function getAutomationHeaders(): Record<string, string> {
  const isAutomated =
    (typeof navigator !== 'undefined' && Boolean(navigator.webdriver || (window as any).__playwright)) ||
    (typeof sessionStorage !== 'undefined' && sessionStorage.getItem('omniact_test_mode') === 'true') ||
    (typeof location !== 'undefined' && location.search.includes('test=true'));
  return isAutomated ? { 'X-Omniact-Automated-Test': '1', 'X-Browser-Automated': '1' } : {};
}

async function request<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const token = cachedSessionToken || (await getSessionToken());
  const res = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { 'X-Omniact-Session': token } : {}),
      ...getAutomationHeaders(),
      ...options?.headers,
    },
  });

  if (!res.ok) {
    let errorDetail = res.statusText;
    try {
      const data = await res.json();
      if (data.detail) errorDetail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
    } catch {}
    throw new Error(errorDetail || `Request failed with status ${res.status}`);
  }

  return res.json();
}

export interface StreamChatCallbacks {
  onStep: (step: any) => void;
  onToken?: (token: string) => void;
  onResponse: (content: string, steps: any[], artifacts: any[], extra?: any) => void;
  onError: (err: any) => void;
  onDone: () => void;
}

export const api = {
  // Status
  getStatus: () => request<SystemStatus>('/api/status'),

  // Conversations
  getConversations: () => request<{ conversations: Conversation[] }>('/api/conversations'),
  createConversation: (title?: string) =>
    request<{ id: string; title: string }>('/api/conversations', {
      method: 'POST',
      body: JSON.stringify({ title: title || 'New Conversation' }),
    }),
  getConversationMessages: (convId: string) =>
    request<{ conversation_id: string; messages: ChatMessage[] }>(`/api/conversations/${convId}`),
  renameConversation: (convId: string, title: string) =>
    request<{ ok: boolean; title: string }>(`/api/conversations/${convId}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    }),
  deleteConversation: (convId: string) =>
    request<{ ok: boolean }>(`/api/conversations/${convId}`, { method: 'DELETE' }),

  // Chat Streaming
  streamChat: async (
    convId: string,
    message: string,
    optionsOrCallbacks: { attachedFiles?: string[]; projectId?: string } | StreamChatCallbacks,
    maybeCallbacks?: StreamChatCallbacks
  ) => {
    let opts: { attachedFiles?: string[]; projectId?: string } = {};
    let callbacks: StreamChatCallbacks;

    if (maybeCallbacks) {
      opts = (optionsOrCallbacks as { attachedFiles?: string[]; projectId?: string }) || {};
      callbacks = maybeCallbacks;
    } else {
      callbacks = optionsOrCallbacks as StreamChatCallbacks;
    }

    try {
      const token = cachedSessionToken || (await getSessionToken());
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { 'X-Omniact-Session': token } : {}),
          ...getAutomationHeaders(),
        },
        body: JSON.stringify({
          conversation_id: convId,
          message,
          attached_files: opts.attachedFiles,
          project_id: opts.projectId,
        }),
      });

      if (!response.ok) {
        throw new Error(`Server returned ${response.status}: ${response.statusText}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      if (!reader) throw new Error('Response stream not readable');

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.startsWith('data: ')) {
            const dataStr = trimmed.slice(6);
            try {
              const event = JSON.parse(dataStr);
              if (event.type === 'step') {
                callbacks.onStep(event.step);
              } else if (event.type === 'token') {
                callbacks.onToken?.(event.token);
              } else if (event.type === 'response') {
                callbacks.onResponse(
                  event.content,
                  event.steps || [],
                  event.artifacts || [],
                  {
                    execution_status: event.execution_status,
                    proof_of_work: event.proof_of_work,
                    proof_of_work_id: event.proof_of_work_id,
                  }
                );
              } else if (event.type === 'done') {
                callbacks.onDone();
              }
            } catch (err) {
              console.warn('Failed to parse SSE event:', dataStr);
            }
          }
        }
      }
      callbacks.onDone();
    } catch (err) {
      callbacks.onError(err);
    }
  },

  // Tasks
  getTasks: (status: 'pending' | 'completed' | 'all' = 'all') =>
    request<{ tasks: TaskItem[] }>(`/api/tasks?status=${status}`),
  createTask: (title: string, due_text: string = '') =>
    request<TaskItem>('/api/tasks', {
      method: 'POST',
      body: JSON.stringify({ title, due_text }),
    }),
  completeTask: (taskId: number) =>
    request<{ task_id: number; updated: boolean }>(`/api/tasks/${taskId}/complete`, {
      method: 'POST',
    }),
  deleteTask: (taskId: number) =>
    request<{ ok: boolean; task_id: number }>(`/api/tasks/${taskId}`, { method: 'DELETE' }),

  // Gmail / Email
  searchEmails: (query: string = '', limit: number = 10) =>
    request<{ ok: boolean; messages: EmailItem[] }>(`/api/emails?q=${encodeURIComponent(query)}&limit=${limit}`),
  draftEmail: (to: string, subject: string, body: string) =>
    request<{ ok: boolean; draft_id?: string; to: string; subject: string }>('/api/emails/draft', {
      method: 'POST',
      body: JSON.stringify({ to, subject, body }),
    }),
  sendEmail: (to: string, subject: string, body: string, attachment_path?: string) =>
    request<{ ok: boolean; message_id?: string; to: string; subject: string; attachment?: string }>('/api/emails/send', {
      method: 'POST',
      body: JSON.stringify({ to, subject, body, attachment_path }),
    }),

  // Google Calendar
  getCalendarEvents: (limit: number = 15) =>
    request<{ ok: boolean; events: CalendarItem[] }>(`/api/calendar?limit=${limit}`),
  createCalendarEvent: (title: string, start_iso: string, end_iso: string, description: string = '') =>
    request<{ ok: boolean; event_id?: string; link?: string }>('/api/calendar', {
      method: 'POST',
      body: JSON.stringify({ title, start_iso, end_iso, description }),
    }),

  // Files & Documents
  getFiles: () => request<{ files: WorkspaceFile[]; workspace_root: string }>('/api/files'),
  previewFile: (path: string) => request<any>(`/api/files/preview?path=${encodeURIComponent(path)}`),
  uploadFiles: async (files: File[], projectId?: string): Promise<{ uploaded: UploadResult[]; count: number }> => {
    const token = cachedSessionToken || (await getSessionToken());
    const formData = new FormData();
    for (const file of files) {
      formData.append('files', file);
    }
    if (projectId) {
      formData.append('project_id', projectId);
    }
    const res = await fetch(`${BASE_URL}/api/files/upload`, {
      method: 'POST',
      headers: {
        ...(token ? { 'X-Omniact-Session': token } : {}),
      },
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Upload failed with status ${res.status}`);
    }
    return res.json();
  },

  // Memory
  getMemories: (q: string = '') => request<{ memories: MemoryItem[] }>(`/api/memory?q=${encodeURIComponent(q)}`),
  saveMemory: (key: string, value: string) =>
    request<{ ok: boolean; key: string; saved: boolean }>('/api/memory', {
      method: 'POST',
      body: JSON.stringify({ key, value }),
    }),
  forgetMemory: (key: string) => request<{ deleted: boolean; key: string }>(`/api/memory/${encodeURIComponent(key)}`, {
    method: 'DELETE',
  }),

  // Action Approvals & Security Center
  getApprovals: () => request<{ approvals: ApprovalItem[] }>('/api/approvals'),
  approveAction: (id: string) => request<any>(`/api/approvals/${id}/approve`, { method: 'POST' }),
  rejectAction: (id: string) => request<{ ok: boolean; approval_id: string }>(`/api/approvals/${id}/reject`, { method: 'POST' }),
  getAutonomousLiveMode: () => request<AutonomousLiveModeStatus>('/api/security/autonomous-live-mode'),
  setAutonomousLiveMode: (enabled: boolean) => request<{ ok: boolean; enabled: boolean; status: AutonomousLiveModeStatus }>('/api/security/autonomous-live-mode', {
    method: 'POST',
    body: JSON.stringify({ enabled }),
  }),

  // Research & Browser
  searchWeb: (query: string) =>
    request<{ query: string; results: SearchResultItem[] }>('/api/research/search', {
      method: 'POST',
      body: JSON.stringify({ query }),
    }),
  browsePage: (url: string) =>
    request<any>('/api/research/browse', {
      method: 'POST',
      body: JSON.stringify({ url }),
    }),

  // Autonomous Scheduler & Reminders
  getSchedulerStatus: () => request<any>('/api/scheduler/status'),
  getScheduledJobs: (status: 'all' | 'active' | 'paused' = 'all') =>
    request<{ jobs: ScheduledJob[] }>(`/api/scheduler/jobs?status=${status}`),
  createScheduledJob: (jobData: Partial<ScheduledJob>) =>
    request<{ ok: boolean; job: ScheduledJob }>('/api/scheduler/jobs', {
      method: 'POST',
      body: JSON.stringify(jobData),
    }),
  getJobDetails: (jobId: string) =>
    request<{ job: ScheduledJob }>(`/api/scheduler/jobs/${encodeURIComponent(jobId)}`),
  pauseScheduledJob: (jobId: string) =>
    request<{ ok: boolean; job_id: string; action: string }>(`/api/scheduler/jobs/${encodeURIComponent(jobId)}/pause`, {
      method: 'POST',
    }),
  resumeScheduledJob: (jobId: string) =>
    request<{ ok: boolean; job_id: string; action: string }>(`/api/scheduler/jobs/${encodeURIComponent(jobId)}/resume`, {
      method: 'POST',
    }),
  deleteScheduledJob: (jobId: string) =>
    request<{ ok: boolean; job_id: string; action: string }>(`/api/scheduler/jobs/${encodeURIComponent(jobId)}`, {
      method: 'DELETE',
    }),
  runJobNow: (jobId: string) =>
    request<{ ok: boolean; job_id: string; triggered_now: boolean }>(`/api/scheduler/jobs/${encodeURIComponent(jobId)}/run`, {
      method: 'POST',
    }),
  getJobExecutions: (jobId?: string, limit: number = 50) =>
    request<{ executions: JobExecution[] }>(
      `/api/scheduler/executions?${jobId ? `job_id=${encodeURIComponent(jobId)}&` : ''}limit=${limit}`
    ),

  // Knowledge Projects & Local RAG
  getKnowledgeProjects: () => request<{ projects: KnowledgeProject[] }>('/api/knowledge/projects'),
  createKnowledgeProject: (name: string, description: string = '') =>
    request<{ ok: boolean; project: KnowledgeProject }>('/api/knowledge/projects', {
      method: 'POST',
      body: JSON.stringify({ name, description }),
    }),
  getKnowledgeProjectDetails: (projectId: string) =>
    request<{ project: KnowledgeProject }>(`/api/knowledge/projects/${encodeURIComponent(projectId)}`),
  deleteKnowledgeProject: (projectId: string) =>
    request<{ ok: boolean; project_id: string }>(`/api/knowledge/projects/${encodeURIComponent(projectId)}`, {
      method: 'DELETE',
    }),
  addDocumentToProject: (projectId: string, docId: string) =>
    request<{ ok: boolean; project_id: string; doc_id: string }>(`/api/knowledge/projects/${encodeURIComponent(projectId)}/documents`, {
      method: 'POST',
      body: JSON.stringify({ doc_id: docId }),
    }),
  removeDocumentFromProject: (projectId: string, docId: string) =>
    request<{ ok: boolean; project_id: string; doc_id: string }>(`/api/knowledge/projects/${encodeURIComponent(projectId)}/documents/${encodeURIComponent(docId)}`, {
      method: 'DELETE',
    }),
  getKnowledgeDocuments: (projectId?: string) =>
    request<{ documents: KnowledgeDocument[] }>(`/api/knowledge/documents${projectId ? `?project_id=${encodeURIComponent(projectId)}` : ''}`),
  deleteKnowledgeDocument: (docId: string) =>
    request<{ ok: boolean; doc_id: string }>(`/api/knowledge/documents/${encodeURIComponent(docId)}`, {
      method: 'DELETE',
    }),
  queryKnowledge: (query: string, projectId?: string, topK: number = 4) =>
    request<RagAnswer>('/api/knowledge/query', {
      method: 'POST',
      body: JSON.stringify({ query, project_id: projectId, top_k: topK }),
    }),

  // Voice & Multimodal (Milestone 3)
  getVoices: () => request<{ voices: VoiceInfo[] }>('/api/voice/voices'),

  transcribeAudio: async (audioBlob: Blob, language?: string): Promise<TranscriptionResult> => {
    const token = cachedSessionToken || (await getSessionToken());
    const formData = new FormData();
    formData.append('audio_file', audioBlob, 'recording.wav');
    if (language) {
      formData.append('language', language);
    }
    const res = await fetch(`${BASE_URL}/api/voice/transcribe`, {
      method: 'POST',
      headers: {
        ...(token ? { 'X-Omniact-Session': token } : {}),
      },
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Transcription failed with status ${res.status}`);
    }
    return res.json();
  },

  synthesizeSpeech: async (text: string, voice: string = 'Samantha', speed: number = 175): Promise<Blob> => {
    const token = cachedSessionToken || (await getSessionToken());
    const res = await fetch(`${BASE_URL}/api/voice/speak`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { 'X-Omniact-Session': token } : {}),
      },
      body: JSON.stringify({ text, voice, speed }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Speech synthesis failed with status ${res.status}`);
    }
    return res.blob();
  },

  analyzeVision: async (imageFile?: File, path?: string, prompt?: string, mode: string = 'general'): Promise<VisionAnalysisResult> => {
    const token = cachedSessionToken || (await getSessionToken());
    const formData = new FormData();
    if (imageFile) {
      formData.append('image_file', imageFile);
    }
    if (path) {
      formData.append('path', path);
    }
    if (prompt) {
      formData.append('prompt', prompt);
    }
    formData.append('mode', mode);

    const res = await fetch(`${BASE_URL}/api/vision/analyze`, {
      method: 'POST',
      headers: {
        ...(token ? { 'X-Omniact-Session': token } : {}),
      },
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Vision analysis failed with status ${res.status}`);
    }
    return res.json();
  },

  scanOCR: async (file?: File, path?: string): Promise<OCRScanResult> => {
    const token = cachedSessionToken || (await getSessionToken());
    const formData = new FormData();
    if (file) {
      formData.append('file', file);
    }
    if (path) {
      formData.append('path', path);
    }

    const res = await fetch(`${BASE_URL}/api/ocr/scan`, {
      method: 'POST',
      headers: {
        ...(token ? { 'X-Omniact-Session': token } : {}),
      },
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `OCR failed with status ${res.status}`);
    }
    return res.json();
  },

  // Milestone 4: Connected Applications
  getConnectors: async (): Promise<{ ok: boolean; connectors: ConnectorItem[]; count: number }> => {
    return request<{ ok: boolean; connectors: ConnectorItem[]; count: number }>('/api/connectors');
  },

  getConnector: async (providerId: string): Promise<{ ok: boolean; connector: ConnectorItem }> => {
    return request<{ ok: boolean; connector: ConnectorItem }>(`/api/connectors/${providerId}`);
  },

  connectConnector: async (providerId: string, payload: ConnectorConnectPayload): Promise<{ ok: boolean; status: ConnectorItem }> => {
    return request<{ ok: boolean; status: ConnectorItem }>(`/api/connectors/${providerId}/connect`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  testConnector: async (providerId: string): Promise<ConnectorTestResult> => {
    return request<ConnectorTestResult>(`/api/connectors/${providerId}/test`, {
      method: 'POST',
    });
  },

  disconnectConnector: async (providerId: string): Promise<{ ok: boolean; status: ConnectorItem }> => {
    return request<{ ok: boolean; status: ConnectorItem }>(`/api/connectors/${providerId}/disconnect`, {
      method: 'POST',
    });
  },

  getGoogleOAuthStatus: async (): Promise<any> => {
    return request<any>('/api/connectors/google/oauth_status');
  },

  authorizeGoogleWorkspace: async (openBrowser: boolean = true): Promise<any> => {
    return request<any>('/api/connectors/google/authorize', {
      method: 'POST',
      body: JSON.stringify({ open_browser: openBrowser }),
    });
  },

  getConnectorAuditLogs: async (provider?: string, limit: number = 50): Promise<{ ok: boolean; logs: ConnectorAuditLog[] }> => {
    const params = new URLSearchParams();
    if (provider) params.append('provider', provider);
    if (limit) params.append('limit', String(limit));
    const qs = params.toString() ? `?${params.toString()}` : '';
    return request<{ ok: boolean; logs: ConnectorAuditLog[] }>(`/api/connectors/audit${qs}`);
  },

  // Milestone 5: Advanced Autonomous Intelligence & Enterprise Workspace

  // 1. Proof of Work (Feature 4)
  getProofOfWorkRecords: async (provider?: string, limit: number = 50): Promise<{ ok: boolean; records: ProofOfWorkRecord[]; count: number }> => {
    const params = new URLSearchParams();
    if (provider) params.append('provider', provider);
    if (limit) params.append('limit', String(limit));
    const qs = params.toString() ? `?${params.toString()}` : '';
    return request<{ ok: boolean; records: ProofOfWorkRecord[]; count: number }>(`/api/pow${qs}`);
  },

  getProofOfWork: async (actionId: string): Promise<{ ok: boolean; record: ProofOfWorkRecord }> => {
    return request<{ ok: boolean; record: ProofOfWorkRecord }>(`/api/pow/${actionId}`);
  },

  // 2. Safe Action Preview & Undo (Feature 6)
  getActionProposals: async (status?: string, limit: number = 50): Promise<{ ok: boolean; proposals: ActionProposal[]; count: number }> => {
    const params = new URLSearchParams();
    if (status) params.append('status', status);
    if (limit) params.append('limit', String(limit));
    const qs = params.toString() ? `?${params.toString()}` : '';
    return request<{ ok: boolean; proposals: ActionProposal[]; count: number }>(`/api/actions/proposals${qs}`);
  },

  approveActionProposal: async (proposalId: string): Promise<{ ok: boolean; status: string }> => {
    return request<{ ok: boolean; status: string }>(`/api/actions/proposals/${proposalId}/approve`, {
      method: 'POST',
    });
  },

  rejectActionProposal: async (proposalId: string): Promise<{ ok: boolean; status: string }> => {
    return request<{ ok: boolean; status: string }>(`/api/actions/proposals/${proposalId}/reject`, {
      method: 'POST',
    });
  },

  undoAction: async (proposalId: string): Promise<{ ok: boolean; message: string; status: string }> => {
    return request<{ ok: boolean; message: string; status: string }>(`/api/actions/undo/${proposalId}`, {
      method: 'POST',
    });
  },

  // 3. Workflow Time Machine (Feature 5)
  getWorkflowRuns: async (limit: number = 50): Promise<{ ok: boolean; runs: WorkflowRun[]; count: number }> => {
    return request<{ ok: boolean; runs: WorkflowRun[]; count: number }>(`/api/workflows/history?limit=${limit}`);
  },

  getWorkflowCheckpoints: async (runId: string): Promise<{ ok: boolean; run_id: string; checkpoints: WorkflowCheckpoint[] }> => {
    return request<{ ok: boolean; run_id: string; checkpoints: WorkflowCheckpoint[] }>(`/api/workflows/${runId}/checkpoints`);
  },

  resumeWorkflow: async (runId: string): Promise<{ ok: boolean; resume_from_step: number; message: string }> => {
    return request<{ ok: boolean; resume_from_step: number; message: string }>(`/api/workflows/${runId}/resume`, {
      method: 'POST',
    });
  },

  branchWorkflow: async (runId: string, fromStepIndex: number, newTitle: string): Promise<{ ok: boolean; branched_run_id: string }> => {
    return request<{ ok: boolean; branched_run_id: string }>(`/api/workflows/${runId}/branch`, {
      method: 'POST',
      body: JSON.stringify({ from_step_index: fromStepIndex, new_title: newTitle }),
    });
  },

  // 4. Interactive Outputs (Feature 2)
  validateInteractiveOutput: async (outputType: string, data: Record<string, any>): Promise<any> => {
    return request<any>('/api/interactive/validate', {
      method: 'POST',
      body: JSON.stringify({ output_type: outputType, data }),
    });
  },

  exportInteractiveXlsx: async (outputType: string, data: Record<string, any>, filename?: string): Promise<any> => {
    return request<any>('/api/interactive/export/xlsx', {
      method: 'POST',
      body: JSON.stringify({ output_type: outputType, data, filename }),
    });
  },

  exportInteractivePdf: async (outputType: string, data: Record<string, any>, filename?: string): Promise<any> => {
    return request<any>('/api/interactive/export/pdf', {
      method: 'POST',
      body: JSON.stringify({ output_type: outputType, data, filename }),
    });
  },

  // 5. Unified Project Workspace (Feature 3)
  getUnifiedProject: async (projectId: string): Promise<{ ok: boolean; project: UnifiedProjectItem }> => {
    return request<{ ok: boolean; project: UnifiedProjectItem }>(`/api/workspace/projects/${projectId}/unified`);
  },

  linkProjectItem: async (projectId: string, itemType: string, itemId: string, metadata?: Record<string, any>): Promise<any> => {
    return request<any>(`/api/workspace/projects/${projectId}/link`, {
      method: 'POST',
      body: JSON.stringify({ item_type: itemType, item_id: itemId, metadata }),
    });
  },

  setProjectMemory: async (projectId: string, key: string, value: any): Promise<any> => {
    return request<any>(`/api/workspace/projects/${projectId}/memory`, {
      method: 'POST',
      body: JSON.stringify({ key, value }),
    });
  },

  queryProjectWorkspace: async (projectId: string, query: string, topK: number = 4): Promise<any> => {
    return request<any>(`/api/workspace/projects/${projectId}/query`, {
      method: 'POST',
      body: JSON.stringify({ query, top_k: topK }),
    });
  },

  // 6. Proactive Intelligence (Feature 1)
  getProactiveRecommendations: async (limit: number = 20): Promise<{ ok: boolean; recommendations: ProactiveRecommendation[]; count: number }> => {
    return request<{ ok: boolean; recommendations: ProactiveRecommendation[]; count: number }>(`/api/proactive/recommendations?limit=${limit}`);
  },

  getDailyBriefing: async (): Promise<DailyBriefing> => {
    return request<DailyBriefing>('/api/proactive/briefing');
  },

  dismissProactiveRecommendation: async (recId: string): Promise<{ ok: boolean; id: string }> => {
    return request<{ ok: boolean; id: string }>(`/api/proactive/recommendations/${recId}/dismiss`, {
      method: 'POST',
    });
  },

  snoozeProactiveRecommendation: async (recId: string, hours: number = 4): Promise<{ ok: boolean; id: string }> => {
    return request<{ ok: boolean; id: string }>(`/api/proactive/recommendations/${recId}/snooze`, {
      method: 'POST',
      body: JSON.stringify({ hours }),
    });
  },

  // 7. AI Developer Mode (Feature 7)
  devInspect: async (repoPath: string, maxDepth: number = 3): Promise<any> => {
    return request<any>('/api/dev/inspect', {
      method: 'POST',
      body: JSON.stringify({ repo_path: repoPath, max_depth: maxDepth }),
    });
  },

  devSearch: async (repoPath: string, query: string, extensions?: string[]): Promise<any> => {
    return request<any>('/api/dev/search', {
      method: 'POST',
      body: JSON.stringify({ repo_path: repoPath, query, extensions }),
    });
  },

  devProposePatch: async (filePath: string, newContent: string, summary: string): Promise<any> => {
    return request<any>('/api/dev/propose_patch', {
      method: 'POST',
      body: JSON.stringify({ file_path: filePath, new_content: newContent, summary }),
    });
  },

  devRunTests: async (repoPath: string, command?: string, timeoutSeconds: number = 30): Promise<any> => {
    return request<any>('/api/dev/run_tests', {
      method: 'POST',
      body: JSON.stringify({ repo_path: repoPath, command, timeout_seconds: timeoutSeconds }),
    });
  },

  devPreparePr: async (repoPath: string, title: string, body?: string, branchName?: string, baseBranch?: string): Promise<any> => {
    return request<any>('/api/dev/prepare_pr', {
      method: 'POST',
      body: JSON.stringify({ repo_path: repoPath, title, body, branch_name: branchName, base_branch: baseBranch }),
    });
  },

  // 8. Workflow Studio (Feature 8)
  listStudioTemplates: async (): Promise<{ ok: boolean; templates: WorkflowTemplate[]; count: number }> => {
    return request<{ ok: boolean; templates: WorkflowTemplate[]; count: number }>('/api/studio/templates');
  },

  saveStudioTemplate: async (template: Partial<WorkflowTemplate>): Promise<any> => {
    return request<any>('/api/studio/templates', {
      method: 'POST',
      body: JSON.stringify(template),
    });
  },

  getStudioTemplate: async (templateId: string): Promise<{ ok: boolean; template: WorkflowTemplate }> => {
    return request<{ ok: boolean; template: WorkflowTemplate }>(`/api/studio/templates/${templateId}`);
  },

  deleteStudioTemplate: async (templateId: string): Promise<{ ok: boolean; template_id: string }> => {
    return request<{ ok: boolean; template_id: string }>(`/api/studio/templates/${templateId}`, {
      method: 'DELETE',
    });
  },

  executeStudioTemplate: async (templateId: string, inputs?: Record<string, any>): Promise<any> => {
    return request<any>(`/api/studio/templates/${templateId}/execute`, {
      method: 'POST',
      body: JSON.stringify({ inputs }),
    });
  },

  resumeStudioWorkflow: async (runId: string, approved: boolean = true): Promise<any> => {
    return request<any>(`/api/studio/workflows/${runId}/resume`, {
      method: 'POST',
      body: JSON.stringify({ approved }),
    });
  },

  // 9. Performance Intelligence (Feature 10)
  getPerformanceSummary: async (): Promise<PerformanceSummary> => {
    return request<PerformanceSummary>('/api/performance/summary');
  },

  exportPerformanceDiagnostics: async (): Promise<any> => {
    return request<any>('/api/performance/export');
  },

  // 10. Team Collaboration (Feature 9)
  getTeamStatus: async (): Promise<any> => {
    return request<any>('/api/team/status');
  },

  getProjectMembers: async (projectId: string): Promise<{ ok: boolean; project_id: string; members: any[] }> => {
    return request<{ ok: boolean; project_id: string; members: any[] }>(`/api/team/projects/${projectId}/members`);
  },
};

