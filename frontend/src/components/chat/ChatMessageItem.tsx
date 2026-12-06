import React, { useState, useRef, useEffect } from 'react';
import { Copy, Check, Volume2, Square, Loader2 } from 'lucide-react';
import { ChatMessage } from '../../types';
import { AgentActivityStepper } from './AgentActivityStepper';
import { ArtifactCard } from './ArtifactCard';
import { ProofOfWorkBadge } from './ProofOfWorkBadge';
import { InteractiveOutputRenderer } from './InteractiveOutputRenderer';
import { OmniactLogo } from '../brand/OmniactLogo';
import { api } from '../../api/client';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface MessageItemProps {
  message: ChatMessage;
  isStreaming?: boolean;
  autoSpeak?: boolean;
}

export const ChatMessageItem: React.FC<MessageItemProps> = ({ message, isStreaming = false }) => {
  const [copied, setCopied] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isLoadingAudio, setIsLoadingAudio] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const isUser = message.role === 'user';

  // Strip markdown formatting for natural speech synthesis
  const cleanTextForSpeech = (md: string) => {
    return md
      .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1') // links
      .replace(/[*_#`~>]/g, '')                // formatting characters
      .replace(/---/g, '')
      .replace(/\|/g, ', ')
      .trim();
  };

  const stopAudio = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current = null;
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsPlaying(false);
    setIsLoadingAudio(false);
  };

  const handleToggleSpeak = async () => {
    if (isPlaying || isLoadingAudio) {
      stopAudio();
      return;
    }

    const plainText = cleanTextForSpeech(message.content);
    if (!plainText) return;

    setIsLoadingAudio(true);
    try {
      const blob = await api.synthesizeSpeech(plainText.slice(0, 3000));
      const audioUrl = URL.createObjectURL(blob);
      const audio = new Audio(audioUrl);
      audioRef.current = audio;

      audio.onended = () => {
        setIsPlaying(false);
        URL.revokeObjectURL(audioUrl);
      };

      audio.onerror = () => {
        fallbackWebSpeech(plainText);
      };

      await audio.play();
      setIsPlaying(true);
    } catch (err) {
      console.warn('Backend TTS failed, falling back to Web Speech API:', err);
      fallbackWebSpeech(plainText);
    } finally {
      setIsLoadingAudio(false);
    }
  };

  const fallbackWebSpeech = (text: string) => {
    if (!('speechSynthesis' in window)) {
      setIsPlaying(false);
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const hasTamil = /[\u0B80-\u0BFF]/.test(text);
    utterance.lang = hasTamil ? 'ta-IN' : 'en-US';
    utterance.onend = () => setIsPlaying(false);
    utterance.onerror = () => setIsPlaying(false);
    window.speechSynthesis.speak(utterance);
    setIsPlaying(true);
  };

  useEffect(() => {
    return () => {
      stopAudio();
    };
  }, []);

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const formattedTime = new Date(message.created_at).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  });

  const extractInteractiveOutput = (text: string): { type: string; data: Record<string, any> } | null => {
    try {
      const match = text.match(/```(?:json)?\s*(\{[\s\S]*?"(?:component_type|type)"[\s\S]*?\})\s*```/);
      if (match && match[1]) {
        const parsed = JSON.parse(match[1]);
        const type = parsed.type || parsed.component_type;
        const data = parsed.data || parsed;
        if (type && data) {
          return { type, data };
        }
      }
    } catch (_) {}
    return null;
  };

  const interactivePayload = message.interactive_output
    ? {
        type: message.interactive_output.type || message.interactive_output.component_type || 'editable_table',
        data: message.interactive_output.data || message.interactive_output,
      }
    : extractInteractiveOutput(message.content);

  // USER MESSAGE: Elegant, compact, right-aligned card
  if (isUser) {
    return (
      <div className="py-3 px-4 sm:px-6">
        <div className="max-w-4xl mx-auto flex justify-end">
          <div className="max-w-2xl bg-[#F1F5F9] dark:bg-[#242D38] border border-[#E2E8F0] dark:border-[#354252] rounded-2xl px-4 py-3 text-sm text-[#0D1117] dark:text-[#F5F7FA] shadow-subtle">
            <div className="text-xs text-[#8C959F] dark:text-[#8392A4] mb-1 flex items-center justify-between gap-4">
              <span className="font-semibold text-[#475569] dark:text-[#B1BDCA]">You</span>
              <span>{formattedTime}</span>
            </div>
            <div className="whitespace-pre-wrap leading-relaxed font-normal">
              {message.content}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ASSISTANT MESSAGE: Open, readable, beautifully aligned column
  return (
    <div className="py-4 px-4 sm:px-6 transition-colors">
      <div className="max-w-4xl mx-auto flex items-start space-x-3.5">
        {/* Avatar */}
        <div className="flex-shrink-0 mt-0.5">
          <OmniactLogo size="sm" />
        </div>

        {/* Message Content Area */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center space-x-2">
              <span className="text-xs font-bold tracking-wide text-[#0D1117] dark:text-[#F5F7FA]">
                OMNIACT
              </span>
              <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-blue-500/10 text-blue-600 dark:text-[#719CF5] border border-blue-500/20 font-bold">
                Agent
              </span>
            </div>

            <div className="flex items-center space-x-2 text-[11px] text-[#8C959F] dark:text-[#8392A4]">
              <span>{formattedTime}</span>

              {/* Text-to-Speech button for assistant responses */}
              {!isStreaming && (
                <button
                  onClick={handleToggleSpeak}
                  title={isPlaying ? "Stop spoken response" : "Read aloud (Spoken response)"}
                  className={`p-1 rounded-md transition-colors ${
                    isPlaying
                      ? 'text-rose-600 bg-rose-50 dark:bg-rose-950/40'
                      : 'hover:text-[#0D1117] dark:hover:text-[#F5F7FA]'
                  }`}
                >
                  {isLoadingAudio ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin text-[#2563EB] dark:text-[#719CF5]" />
                  ) : isPlaying ? (
                    <Square className="w-3.5 h-3.5 fill-current" />
                  ) : (
                    <Volume2 className="w-3.5 h-3.5" />
                  )}
                </button>
              )}

              {/* Copy button */}
              <button
                onClick={handleCopy}
                title="Copy message"
                className="hover:text-[#0D1117] dark:hover:text-[#F5F7FA] transition-colors p-1"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              </button>
            </div>
          </div>

          {/* Real Agent Execution Stepper */}
          {message.steps && message.steps.length > 0 && (
            <AgentActivityStepper
              steps={message.steps}
              isStreaming={isStreaming}
              status={message.execution_status}
              messageContent={message.content}
            />
          )}

          {/* Markdown Content */}
          <div className="prose-omniact text-xs sm:text-sm text-[#0D1117] dark:text-[#F5F7FA] break-words leading-relaxed">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
          </div>

          {/* Interactive Output Component (Table, Chart, Timeline, Kanban, Financial Summary) */}
          {interactivePayload && (
            <div className="mt-3.5">
              <InteractiveOutputRenderer type={interactivePayload.type} data={interactivePayload.data} />
            </div>
          )}

          {/* Proof of Work Badge */}
          {(message.proof_of_work || message.proof_of_work_id) && (
            <div className="mt-3.5">
              <ProofOfWorkBadge record={message.proof_of_work} actionId={message.proof_of_work_id} />
            </div>
          )}

          {/* Downloadable Deliverables / Artifacts */}
          {(() => {
            const explicitArtifacts = message.artifacts || [];
            const existingUrls = new Set(explicitArtifacts.map(a => a.download_url || a.relative_path));
            const syntheticArtifacts: typeof explicitArtifacts = [];

            if (message.content) {
              const docMatches = Array.from(
                message.content.matchAll(/https:\/\/docs\.google\.com\/document\/d\/([a-zA-Z0-9_-]+)(?:\/[a-zA-Z0-9_#-]+)?/g)
              );
              for (const m of docMatches) {
                const fullUrl = m[0];
                if (!existingUrls.has(fullUrl)) {
                  existingUrls.add(fullUrl);
                  syntheticArtifacts.push({
                    name: 'Google Document',
                    relative_path: fullUrl,
                    download_url: fullUrl,
                    preview_url: fullUrl,
                    type: 'gdoc',
                    extension: 'gdoc',
                    size_bytes: 0,
                    size_formatted: 'Cloud Document',
                  });
                }
              }

              const sheetMatches = Array.from(
                message.content.matchAll(/https:\/\/docs\.google\.com\/spreadsheets\/d\/([a-zA-Z0-9_-]+)(?:\/[a-zA-Z0-9_#-]+)?/g)
              );
              for (const m of sheetMatches) {
                const fullUrl = m[0];
                if (!existingUrls.has(fullUrl)) {
                  existingUrls.add(fullUrl);
                  syntheticArtifacts.push({
                    name: 'Google Spreadsheet',
                    relative_path: fullUrl,
                    download_url: fullUrl,
                    preview_url: fullUrl,
                    type: 'gsheet',
                    extension: 'gsheet',
                    size_bytes: 0,
                    size_formatted: 'Cloud Spreadsheet',
                  });
                }
              }
            }

            const allArtifacts = [...explicitArtifacts, ...syntheticArtifacts];

            if (allArtifacts.length === 0) return null;

            return (
              <div className="mt-3.5 space-y-2">
                <div className="text-[11px] font-semibold text-[#8C959F] dark:text-[#8392A4] uppercase tracking-wider">
                  Generated Deliverables ({allArtifacts.length})
                </div>
                {allArtifacts.map((art, idx) => (
                  <ArtifactCard key={idx} artifact={art} />
                ))}
              </div>
            );
          })()}
        </div>
      </div>
    </div>
  );
};
