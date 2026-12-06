import React, { useEffect, useRef, useState } from 'react';
import { useApp } from '../../context/AppContext';
import { api } from '../../api/client';
import { AgentStep, ChatMessage } from '../../types';
import { ChatMessageItem } from './ChatMessageItem';
import { ChatInput } from './ChatInput';
import { OmniactLogo } from '../brand/OmniactLogo';

export const ChatView: React.FC = () => {
  const { activeConversationId, pendingPrompt, setPendingPrompt, refreshConversations } = useApp();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputVal, setInputVal] = useState('');
  const [loading, setLoading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingSteps, setStreamingSteps] = useState<AgentStep[]>([]);
  const [streamingContent, setStreamingContent] = useState('');
  const [autoRead, setAutoRead] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    if (!activeConversationId) return;
    setLoading(true);
    api.getConversationMessages(activeConversationId)
      .then(res => {
        setMessages(res.messages || []);
      })
      .catch(err => console.error('Failed to load messages:', err))
      .finally(() => setLoading(false));
  }, [activeConversationId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingSteps]);

  useEffect(() => {
    if (pendingPrompt) {
      setInputVal(pendingPrompt);
      setPendingPrompt(null);
    }
  }, [pendingPrompt, setPendingPrompt]);

  const handleSpeakText = async (text: string) => {
    try {
      const clean = text.replace(/[*_#`~>]/g, '').trim().slice(0, 2000);
      if (!clean) return;
      const blob = await api.synthesizeSpeech(clean);
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audio.onended = () => URL.revokeObjectURL(url);
      await audio.play();
    } catch {
      // Fallback to browser SpeechSynthesis
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(new SpeechSynthesisUtterance(text.slice(0, 1000)));
      }
    }
  };

  const handleSendMessage = async (textToSend?: string, attachedFiles?: string[], projectId?: string) => {
    const text = (textToSend !== undefined ? textToSend : inputVal).trim();
    if ((!text && (!attachedFiles || attachedFiles.length === 0)) || !activeConversationId || isStreaming) return;

    setInputVal('');

    const displayContent = text || (attachedFiles && attachedFiles.length > 0 ? `[Attached ${attachedFiles.length} file(s)]` : '');

    const userMsg: ChatMessage = {
      id: `temp-${Date.now()}`,
      conversation_id: activeConversationId,
      role: 'user',
      content: displayContent,
      created_at: new Date().toISOString(),
    };

    setMessages(prev => [...prev, userMsg]);
    setIsStreaming(true);
    setStreamingSteps([]);
    setStreamingContent('');

    let currentSteps: AgentStep[] = [];

    await api.streamChat(
      activeConversationId,
      text || 'Please analyze and summarize the attached files.',
      { attachedFiles, projectId },
      {
        onStep: (step: AgentStep) => {
          currentSteps = [...currentSteps, step];
          setStreamingSteps(currentSteps);
        },
        onToken: (token: string) => {
          setStreamingContent(prev => prev + token);
        },
        onResponse: (content: string, steps: AgentStep[], artifacts: any[], extra?: any) => {
          setStreamingContent('');
          const assistantMsg: ChatMessage = {
            id: `resp-${Date.now()}`,
            conversation_id: activeConversationId,
            role: 'assistant',
            content,
            steps: steps && steps.length > 0 ? steps : currentSteps,
            artifacts,
            execution_status: extra?.execution_status,
            proof_of_work: extra?.proof_of_work,
            proof_of_work_id: extra?.proof_of_work_id,
            created_at: new Date().toISOString(),
          };
          setMessages(prev => [...prev, assistantMsg]);
          setStreamingSteps([]);
          if (autoRead && content) {
            handleSpeakText(content);
          }
        },
        onError: (err: any) => {
          const errorMsg: ChatMessage = {
            id: `err-${Date.now()}`,
            conversation_id: activeConversationId,
            role: 'assistant',
            content: `⚠️ Action could not be completed: ${err.message || 'Unknown error occurred'}`,
            created_at: new Date().toISOString(),
          };
          setMessages(prev => [...prev, errorMsg]);
          setStreamingSteps([]);
        },
        onDone: () => {
          setIsStreaming(false);
          refreshConversations();
        },
      }
    );
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#FAFAFA] dark:bg-[#12161D] overflow-hidden">
      {/* Main Workspace Area */}
      {loading ? (
        <div className="flex-1 flex items-center justify-center text-xs text-[#8C959F] dark:text-[#8392A4]">
          <span>Connecting to spatial runtime...</span>
        </div>
      ) : messages.length === 0 ? (
        /* ULTRA-MINIMAL NEW SESSION COMPOSITION */
        /* Middle-to-lower central viewport: "What would you like to accomplish?" directly above compact input */
        <div className="flex-1 flex flex-col items-center justify-center px-4 pt-12 pb-24 select-none">
          <div className="w-full max-w-[680px] flex flex-col items-center space-y-6">
            <h1 className="text-2xl sm:text-3xl font-medium tracking-tight text-[#0D1117] dark:text-[#F8FAFC] text-center">
              What would you like to accomplish?
            </h1>

            <div className="w-full">
              <ChatInput
                mode="hero"
                value={inputVal}
                onChange={setInputVal}
                onSend={(text, files, proj) => handleSendMessage(text, files, proj)}
                isStreaming={isStreaming}
              />
            </div>
          </div>
        </div>
      ) : (
        /* ACTIVE CONVERSATION EXPERIENCE: Centered readable column with docked compact input */
        <div className="flex-1 flex flex-col h-full overflow-hidden">
          <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-6">
            <div className="max-w-3xl mx-auto space-y-4">
              {messages.map((msg, idx) => (
                <ChatMessageItem key={msg.id || idx} message={msg} />
              ))}

              {/* Live Streaming Placeholder */}
              {isStreaming && (streamingSteps.length > 0 || streamingContent.length > 0) && (
                <div className="py-4 px-4 sm:px-6 bg-white/70 dark:bg-[#1E252F]/70 border border-[#E2E8F0] dark:border-[#2D3748] rounded-2xl">
                  <div className="flex items-start space-x-3.5">
                    <OmniactLogo size="sm" />
                    <div className="flex-1 min-w-0">
                      <span className="text-xs font-bold tracking-wide text-[#0D1117] dark:text-[#F8FAFC] block mb-2">
                        OMNIACT
                      </span>
                      <ChatMessageItem
                        message={{
                          id: 'live-stream',
                          conversation_id: activeConversationId || '',
                          role: 'assistant',
                          content: streamingContent || '*Evaluating request, selecting tools, and executing...*',
                          steps: streamingSteps,
                          created_at: new Date().toISOString(),
                        }}
                        isStreaming={true}
                      />
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          </div>

          {/* Bottom Docked Compact Input Bar */}
          <div className="p-4 border-t border-[#E2E8F0]/70 dark:border-[#2D3748] bg-white/70 dark:bg-[#161C24]/80 backdrop-blur-md">
            <ChatInput
              mode="docked"
              value={inputVal}
              onChange={setInputVal}
              onSend={(text, files, proj) => handleSendMessage(text, files, proj)}
              isStreaming={isStreaming}
            />
          </div>
        </div>
      )}
    </div>
  );
};
