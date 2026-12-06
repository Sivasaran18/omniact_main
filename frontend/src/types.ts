export type AppView = 
  | 'chat' 
  | 'email' 
  | 'tasks' 
  | 'automations'
  | 'files' 
  | 'knowledge'
  | 'memory' 
  | 'research' 
  | 'calendar' 
  | 'approvals'
  | 'connectors'
  | 'developer'
  | 'studio'
  | 'performance';

export interface SystemStatus {
  status: string;
  timestamp: string;
  user_id: string;
  ollama: {
    connected: boolean;
    model: string;
    state: string;
    base_url: string;
  };
  google: {
    connected: boolean;
    error: string;
  };
  tools: {
    count: number;
    available: string[];
  };
  workspace: {
    path: string;
  };
  pending_approvals_count: number;
  scheduler?: {
    running: boolean;
    active_jobs: number;
    total_jobs: number;
    total_runs: number;
    timezone: string;
    current_time_iso: string;
    next_scheduled_run?: {
      title: string;
      next_run_iso: string;
    } | null;
  };
  multimodal?: {
    voice_stt: {
      available: boolean;
      engine: string;
      model: string;
      languages: string[];
    };
    voice_tts: {
      available: boolean;
      engine: string;
      default_voice: string;
      voices: string[];
    };
    vision: {
      available: boolean;
      model: string;
      modes: string[];
    };
    ocr: {
      available: boolean;
      engine: string;
      scanned_detection: boolean;
    };
  };
  connectors?: {
    total_count: number;
    connected_count: number;
    connected_providers: string[];
  };
}

export interface Conversation {
  id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
  last_message?: string;
}

export interface AgentStep {
  id: number;
  type: string;
  phase: string;
  label: string;
  timestamp: string;
}

export interface FileArtifact {
  name: string;
  relative_path: string;
  extension: string;
  size_bytes: number;
  size_formatted: string;
  type: string;
  download_url: string;
  preview_url: string;
}

export interface ChatMessage {
  id: number | string;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  steps?: AgentStep[];
  artifacts?: FileArtifact[];
  proof_of_work?: ProofOfWorkRecord;
  proof_of_work_id?: string;
  execution_status?: 'completed' | 'failed' | 'blocked' | 'awaiting_approval' | 'partially_completed' | 'running' | 'draft_ready' | 'scheduled' | 'simulated' | 'actually_sent';
  interactive_output?: any;
  created_at: string;
}

export interface TaskItem {
  id: number;
  user_id?: string;
  title: string;
  due_text: string;
  done: number;
  created_at?: string;
}

export interface EmailItem {
  id: string;
  from: string;
  subject: string;
  date: string;
  snippet: string;
}

export interface CalendarItem {
  id: string;
  summary: string;
  start?: {
    dateTime?: string;
    date?: string;
  };
  end?: {
    dateTime?: string;
    date?: string;
  };
}

export interface WorkspaceFile {
  name: string;
  relative_path: string;
  extension: string;
  type?: string;
  size_bytes: number;
  size_formatted: string;
  mtime: number;
  mtime_formatted: string;
  is_pdf: boolean;
  is_docx: boolean;
  is_pptx?: boolean;
  is_xlsx?: boolean;
  is_csv?: boolean;
  is_image?: boolean;
  is_markdown: boolean;
  download_url: string;
  preview_url: string;
}

export interface KnowledgeProject {
  id: string;
  user_id: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
  document_count?: number;
  documents?: KnowledgeDocument[];
}

export interface KnowledgeDocument {
  id: string;
  user_id: string;
  file_name: string;
  file_path: string;
  file_hash: string;
  format: string;
  project_id?: string | null;
  chunk_count: number;
  created_at: string;
}

export interface RagCitation {
  index: number;
  source_file: string;
  section_label: string;
  text: string;
  similarity: number;
}

export interface RagAnswer {
  answer: string;
  citations: RagCitation[];
  grounded: boolean;
  project_id?: string | null;
}

export interface UploadResult {
  name: string;
  relative_path: string;
  extension: string;
  size_bytes: number;
  size_formatted: string;
  download_url: string;
  preview_url: string;
  indexed: boolean;
  chunks_count: number;
  project_id?: string | null;
}

export interface DocumentPreviewData {
  name: string;
  relative_path: string;
  extension: string;
  type: 'pdf' | 'pptx' | 'xlsx' | 'csv' | 'docx' | 'text' | 'image' | string;
  size_formatted: string;
  content?: string;
  slide_count?: number;
  slides?: Array<{
    slide_number: number;
    title: string;
    content: string[];
    notes?: string;
  }>;
  sheet_count?: number;
  sheets?: Array<{
    sheet_name: string;
    total_rows: number;
    total_cols: number;
    headers: string[];
    sample_rows: string[][];
  }>;
  row_count?: number;
  total_rows?: number;
  headers?: string[];
  sample_rows?: string[][];
  word_count?: number;
  message?: string;
  download_url?: string;
}

export interface MemoryItem {
  key: string;
  value: string;
  updated_at?: string;
}

export interface ApprovalItem {
  id: string;
  action: string;
  preview: string;
  status: string;
  created_at?: string;
  expires_at: string;
}

export interface AutonomousLiveModeStatus {
  enabled: boolean;
  can_enable: boolean;
  connected_account: string | null;
  scopes_valid: boolean;
  live_env_configured: boolean;
  backend_mode: 'live' | 'safe_mock';
  is_test_env: boolean;
  warning_message?: string;
}

export interface SearchResultItem {
  title: string;
  href: string;
  body: string;
}

export interface ScheduledJob {
  id: string;
  user_id: string;
  title: string;
  job_type: 'reminder' | 'email' | 'workflow' | 'task_trigger';
  schedule_type: 'once' | 'daily' | 'weekly' | 'interval';
  run_at_iso?: string;
  time_of_day?: string;
  day_of_week?: number;
  interval_seconds?: number;
  timezone_name: string;
  payload: Record<string, any>;
  enabled: number;
  next_run_iso?: string;
  last_run_iso?: string;
  total_runs: number;
  recovery_policy: string;
  created_at?: string;
  updated_at?: string;
}

export interface JobExecution {
  id: number;
  job_id: string;
  user_id: string;
  status: 'success' | 'failed' | 'running' | 'missed' | 'interrupted';
  scheduled_for_iso?: string;
  started_at_iso?: string;
  finished_at_iso?: string;
  duration_ms?: number;
  result_summary?: string;
  error_message?: string;
  deliverables?: FileArtifact[];
  created_at?: string;
}

export interface VoiceInfo {
  id: string;
  name: string;
  language: string;
  gender: string;
  description: string;
  installed: boolean;
}

export interface TranscriptionResult {
  ok: boolean;
  text: string;
  language: string;
  language_probability?: number;
  is_tanglish?: boolean;
  duration_seconds: number;
  segment_count?: number;
  error?: string;
}

export interface VisionAnalysisResult {
  ok: boolean;
  mode: string;
  model: string;
  raw_analysis: string;
  safe_analysis: string;
  has_injection_risk: boolean;
  prompt_used?: string;
  metadata?: {
    format: string;
    width: number;
    height: number;
    file_name?: string;
  };
  error?: string;
}

export interface OCRScanResult {
  ok: boolean;
  format?: string;
  is_scanned: boolean;
  file_name?: string;
  page_count: number;
  full_text: string;
  pages?: Array<{
    page_number: number;
    text: string;
    is_ocr: boolean;
    char_count: number;
  }>;
  error?: string;
}

export interface ConnectorItem {
  provider_id: string;
  name: string;
  category: string;
  description: string;
  connected: boolean;
  account: string | null;
  scopes: string[];
  capabilities: string[];
  last_checked: string | null;
  error: string | null;
  status_state?:
    | 'connected'
    | 'checking'
    | 'missing_permission'
    | 'not_configured'
    | 'connection_failed'
    | 'error'
    | 'token_expired'
    | 'invalid_credentials'
    | 'reconnect_required';
  setup_hint?: string | null;
  required_scopes?: string[];
}

export interface ConnectorAuditLog {
  id: number;
  user_id: string;
  provider: string;
  action: string;
  target: string;
  status: string;
  details: Record<string, any>;
  created_at: string;
}

export interface ConnectorConnectPayload {
  token?: string;
  api_key?: string;
  url?: string;
  name?: string;
  scopes?: string[];
  [key: string]: any;
}

export interface ConnectorTestResult {
  ok: boolean;
  provider_id?: string;
  status?: string;
  error?: string;
  message?: string;
  account?: string;
  [key: string]: any;
}

// ---------------------------------------------------------------------------
// Milestone 5: Advanced Autonomous Intelligence & Enterprise Workspace Types
// ---------------------------------------------------------------------------

export interface ProofOfWorkRecord {
  id: number;
  action_id: string;
  user_id: string;
  tool_name: string;
  provider: string;
  status: string;
  planned_steps: string[];
  executed_steps: string[];
  evidence: Record<string, any>;
  artifacts: Array<{ name?: string; path?: string; [key: string]: any }>;
  summary: string;
  created_at: string;
}

export interface ActionProposal {
  id: string;
  user_id: string;
  action_type: string;
  target_resource: string;
  summary: string;
  diff_text: string;
  payload: Record<string, any>;
  reversible: boolean;
  reversal_type: string;
  reversal_metadata: Record<string, any>;
  status: 'pending' | 'approved' | 'rejected' | 'executed' | 'reverted';
  created_at: string;
  resolved_at?: string;
}

export interface WorkflowRun {
  run_id: string;
  user_id: string;
  title: string;
  status: string;
  total_steps: number;
  current_step: number;
  context: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface WorkflowCheckpoint {
  checkpoint_id: string;
  run_id: string;
  step_index: number;
  step_name: string;
  status: string;
  state_snapshot: Record<string, any>;
  artifacts: any[];
  has_side_effects: boolean;
  side_effect_key: string;
  error: string;
  created_at: string;
}

export interface ProactiveRecommendation {
  id: string;
  user_id: string;
  category: 'calendar' | 'task' | 'email' | 'approval' | 'briefing';
  title: string;
  reasoning: string;
  priority: 'urgent' | 'high' | 'medium' | 'low';
  evidence: Record<string, any>;
  suggested_action: string;
  action_payload: Record<string, any>;
  status: 'active' | 'dismissed' | 'snoozed' | 'executed';
  created_at: string;
}

export interface DailyBriefing {
  ok: boolean;
  greeting: string;
  date: string;
  briefing_text: string;
  active_recommendations_count: number;
  urgent_count: number;
  recommendations: ProactiveRecommendation[];
}

export interface WorkflowTemplateNode {
  id: string;
  name: string;
  type: 'agent_reasoning' | 'tool_call' | 'condition' | 'approval_gate' | 'output';
  tool_name?: string;
  parameters: Record<string, any>;
  requires_approval: boolean;
  output_variable?: string;
}

export interface WorkflowTemplate {
  id: string;
  user_id: string;
  title: string;
  description: string;
  trigger_type: 'manual' | 'schedule' | 'file_upload';
  trigger_config: Record<string, any>;
  nodes: WorkflowTemplateNode[];
  variables: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PerformanceSummary {
  ok: boolean;
  total_records: number;
  avg_latency_ms: number;
  success_rate_pct: number;
  slowest_tools: Array<{ tool: string; avg_latency_ms: number; call_count: number }>;
  recent_metrics: Array<{ type: string; identifier: string; duration_ms: number; status: string; timestamp: string }>;
  baseline_comparison: string;
}

export interface UnifiedProjectItem {
  id: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
  document_count: number;
  documents: Array<{
    id: number;
    relative_path: string;
    file_name: string;
    file_type: string;
    chunk_count: number;
    size_bytes: number;
    updated_at: string;
  }>;
  tasks: Array<{ task_id: string; title?: string; linked_at: string }>;
  conversations: Array<{ conversation_id: string; title?: string; linked_at: string }>;
  automations: Array<{ job_id: string; title?: string; linked_at: string }>;
  repositories: Array<{ repo_name: string; linked_at: string }>;
  project_memory: Record<string, any>;
}




