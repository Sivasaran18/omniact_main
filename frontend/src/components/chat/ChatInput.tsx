import React, { useRef, useEffect, useState } from 'react';
import { ArrowUp, StopCircle, Paperclip, Upload, X, Loader2, FileText, Presentation, FileSpreadsheet, Image as ImageIcon, Database, Mic, MicOff, Radio } from 'lucide-react';
import { api } from '../../api/client';
import { UploadResult } from '../../types';

interface ChatInputProps {
  value: string;
  onChange: (val: string) => void;
  onSend: (text?: string, attachedFiles?: string[], projectId?: string) => void;
  isStreaming: boolean;
  disabled?: boolean;
  activeProjectId?: string;
  mode?: 'hero' | 'docked';
}

export const ChatInput: React.FC<ChatInputProps> = ({
  value,
  onChange,
  onSend,
  isStreaming,
  disabled = false,
  activeProjectId,
  mode = 'docked',
}) => {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [attachments, setAttachments] = useState<UploadResult[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  // Voice recording state
  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [transcribeNotice, setTranscribeNotice] = useState<string | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const timerIntervalRef = useRef<any>(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      const scrollHeight = textareaRef.current.scrollHeight;
      const maxHeight = 160;
      textareaRef.current.style.height = `${Math.min(Math.max(scrollHeight, 24), maxHeight)}px`;
    }
  }, [value]);

  useEffect(() => {
    return () => {
      if (timerIntervalRef.current) clearInterval(timerIntervalRef.current);
    };
  }, []);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (!isStreaming && (value.trim() || attachments.length > 0)) {
        handleSubmit();
      }
    }
  };

  const handleFiles = async (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;
    setIsUploading(true);
    setUploadError(null);
    try {
      const filesArray = Array.from(fileList);
      const res = await api.uploadFiles(filesArray, activeProjectId);
      if (res.uploaded && res.uploaded.length > 0) {
        setAttachments(prev => [...prev, ...res.uploaded]);
      }
    } catch (err: any) {
      setUploadError(err.message || 'File upload failed');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const removeAttachment = (indexToRemove: number) => {
    setAttachments(prev => prev.filter((_, idx) => idx !== indexToRemove));
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioChunksRef.current = [];
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          audioChunksRef.current.push(e.data);
        }
      };

      mediaRecorder.onstop = async () => {
        stream.getTracks().forEach(track => track.stop());
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/wav' });
        await handleAudioTranscription(audioBlob);
      };

      mediaRecorder.start();
      setIsRecording(true);
      setRecordingSeconds(0);
      setTranscribeNotice(null);

      timerIntervalRef.current = setInterval(() => {
        setRecordingSeconds(prev => prev + 1);
      }, 1000);
    } catch (err: any) {
      console.error('Microphone access denied:', err);
      setUploadError('Microphone access denied. Please grant permission in your browser.');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      if (timerIntervalRef.current) clearInterval(timerIntervalRef.current);
    }
  };

  const toggleRecording = () => {
    if (isRecording) {
      stopRecording();
    } else {
      startRecording();
    }
  };

  const handleAudioTranscription = async (blob: Blob) => {
    setIsTranscribing(true);
    try {
      const res = await api.transcribeAudio(blob);
      if (res.ok && res.text) {
        const langLabel = res.is_tanglish
          ? 'Tanglish'
          : res.language === 'ta'
          ? 'Tamil'
          : res.language.toUpperCase();
        setTranscribeNotice(`Transcribed (${langLabel})`);
        onChange(value ? `${value} ${res.text}` : res.text);
      } else {
        setTranscribeNotice('No speech recognized.');
      }
    } catch (err: any) {
      console.error('Transcription error:', err);
      setUploadError(err.message || 'Speech transcription failed');
    } finally {
      setIsTranscribing(false);
    }
  };

  const handleSubmit = () => {
    if (isStreaming || isUploading || isRecording) return;
    const text = value.trim();
    if (!text && attachments.length === 0) return;

    const filePaths = attachments.map(a => a.relative_path);
    onSend(text, filePaths, activeProjectId);
    setAttachments([]);
    setTranscribeNotice(null);
  };

  const getFileIcon = (ext: string) => {
    const e = ext.toLowerCase();
    if (e === '.pdf' || e === '.docx') return <FileText className="w-3.5 h-3.5 text-blue-500" />;
    if (e === '.pptx') return <Presentation className="w-3.5 h-3.5 text-amber-500" />;
    if (e === '.xlsx' || e === '.xls') return <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-500" />;
    if (e === '.csv' || e === '.tsv') return <Database className="w-3.5 h-3.5 text-teal-500" />;
    if (['.png', '.jpg', '.jpeg', '.webp', '.gif'].includes(e)) return <ImageIcon className="w-3.5 h-3.5 text-purple-500" />;
    return <FileText className="w-3.5 h-3.5 text-zinc-500" />;
  };

  const isImageAttachment = (ext: string) => ['.png', '.jpg', '.jpeg', '.webp', '.gif'].includes(ext.toLowerCase());

  const formatTimer = (secs: number) => {
    const m = Math.floor(secs / 60);
    const s = secs % 60;
    return `${m}:${s < 10 ? '0' : ''}${s}`;
  };

  return (
    <div className="w-full max-w-[680px] mx-auto">
      {/* Upload error banner */}
      {uploadError && (
        <div className="mb-2 px-3 py-1.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 text-rose-700 dark:text-rose-400 text-xs flex items-center justify-between animate-in fade-in">
          <span>{uploadError}</span>
          <button onClick={() => setUploadError(null)} className="p-0.5 hover:text-rose-900">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Transcribe Notice */}
      {transcribeNotice && (
        <div className="mb-2 px-3 py-1.5 rounded-xl bg-blue-50 dark:bg-[#719CF5]/10 border border-blue-200 dark:border-[#719CF5]/30 text-blue-800 dark:text-[#719CF5] text-xs flex items-center justify-between animate-in fade-in">
          <span className="flex items-center space-x-1.5">
            <Radio className="w-3 h-3 text-[#2563EB] dark:text-[#719CF5] animate-pulse" />
            <span>{transcribeNotice}</span>
          </span>
          <button onClick={() => setTranscribeNotice(null)} className="p-0.5 hover:text-blue-900">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Attachment chips */}
      {attachments.length > 0 && (
        <div className="mb-2 flex flex-wrap gap-1.5">
          {attachments.map((att, idx) => (
            <div
              key={idx}
              className="flex items-center space-x-1.5 px-2 py-1 rounded-lg bg-white dark:bg-[#202732] border border-[#E2E8F0] dark:border-[#333F4E] text-xs text-[#0D1117] dark:text-[#F8FAFC] shadow-2xs animate-in fade-in"
            >
              {isImageAttachment(att.extension) ? (
                <div className="relative w-4 h-4 rounded overflow-hidden bg-black/5 flex-shrink-0">
                  <img
                    src={`/api/files/preview?path=${encodeURIComponent(att.relative_path)}`}
                    alt={att.name}
                    className="w-full h-full object-cover"
                    onError={(e) => {
                      (e.target as HTMLElement).style.display = 'none';
                    }}
                  />
                </div>
              ) : (
                getFileIcon(att.extension)
              )}
              <span className="font-medium truncate max-w-[120px]">{att.name}</span>
              <button
                type="button"
                onClick={() => removeAttachment(idx)}
                className="p-0.5 text-[#8C959F] hover:text-rose-500 rounded transition-colors"
                title="Remove attachment"
              >
                <X className="w-3 h-3" />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* COMPACT COMMAND BAR: All controls in ONE horizontal row */}
      {/* [ Attachment ] [ Upload ] [ Voice ] [ Ask OMNIACT to do anything... ] [ Send ↑ ] */}
      <div
        onDragOver={e => { e.preventDefault(); setIsDragging(true); }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={e => {
          e.preventDefault();
          setIsDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`relative flex items-center min-h-[54px] px-3.5 py-1.5 rounded-2xl bg-white dark:bg-[#1E252F] border ${
          isRecording
            ? 'border-rose-500 ring-2 ring-rose-500/20 bg-rose-50/10'
            : isDragging
            ? 'border-[#719CF5] bg-blue-50/20 dark:bg-[#719CF5]/10'
            : 'border-[#E2E8F0] dark:border-[#2D3748]'
        } shadow-sm hover:border-[#CBD5E1] dark:hover:border-[#3E4C60] focus-within:border-[#2563EB]/60 dark:focus-within:border-[#719CF5]/60 focus-within:ring-2 focus-within:ring-[#2563EB]/10 dark:focus-within:ring-[#719CF5]/15 transition-all`}
      >
        {/* Hidden file input */}
        <input
          type="file"
          ref={fileInputRef}
          multiple
          onChange={e => handleFiles(e.target.files)}
          className="hidden"
          accept=".pdf,.docx,.pptx,.xlsx,.xls,.csv,.tsv,.txt,.md,.png,.jpg,.jpeg,.webp"
        />

        {/* Inline Left Controls: [ Attachment ] [ Upload ] [ Voice ] */}
        <div className="flex items-center space-x-1 flex-shrink-0 mr-1.5">
          {/* Attachment button */}
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled || isStreaming || isUploading || isRecording}
            title="Attach file (PDF, PPTX, DOCX, XLSX, Images)"
            className="p-1.5 rounded-xl text-[#64748B] hover:text-[#0D1117] dark:text-[#94A3B8] dark:hover:text-[#F8FAFC] hover:bg-black/5 dark:hover:bg-white/5 transition-colors disabled:opacity-50"
          >
            {isUploading ? (
              <Loader2 className="w-4 h-4 animate-spin text-[#2563EB] dark:text-[#719CF5]" />
            ) : (
              <Paperclip className="w-4 h-4 stroke-[1.75]" />
            )}
          </button>

          {/* Upload button */}
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled || isStreaming || isUploading || isRecording}
            title="Upload document or data file"
            className="p-1.5 rounded-xl text-[#64748B] hover:text-[#0D1117] dark:text-[#94A3B8] dark:hover:text-[#F8FAFC] hover:bg-black/5 dark:hover:bg-white/5 transition-colors disabled:opacity-50"
          >
            <Upload className="w-4 h-4 stroke-[1.75]" />
          </button>

          {/* Voice Input button */}
          <button
            type="button"
            onClick={toggleRecording}
            disabled={disabled || isStreaming || isUploading || isTranscribing}
            title={
              isRecording
                ? "Click to stop recording"
                : "Voice Input (faster-whisper: English, தமிழ், Tanglish)"
            }
            className={`p-1.5 rounded-xl transition-all ${
              isRecording
                ? 'bg-rose-500 text-white animate-pulse shadow-xs'
                : isTranscribing
                ? 'bg-blue-100 dark:bg-[#719CF5]/20 text-[#2563EB] dark:text-[#719CF5]'
                : 'text-[#64748B] hover:text-[#0D1117] dark:text-[#94A3B8] dark:hover:text-[#F8FAFC] hover:bg-black/5 dark:hover:bg-white/5'
            }`}
          >
            {isTranscribing ? (
              <Loader2 className="w-4 h-4 animate-spin text-[#2563EB] dark:text-[#719CF5]" />
            ) : isRecording ? (
              <MicOff className="w-4 h-4" />
            ) : (
              <Mic className="w-4 h-4 stroke-[1.75]" />
            )}
          </button>
        </div>

        {/* Center Text Area or Voice Recording State */}
        <div className="flex-1 min-w-0 mx-1 flex items-center">
          {isRecording ? (
            <div className="flex items-center space-x-2 py-1 text-xs font-semibold text-rose-600 dark:text-rose-400">
              <span className="w-2 h-2 rounded-full bg-rose-500 animate-ping"></span>
              <span>Listening... {formatTimer(recordingSeconds)}</span>
              <span className="text-[11px] text-[#64748B] dark:text-[#8392A4] font-normal hidden sm:inline">
                (Click mic to finish)
              </span>
            </div>
          ) : (
            <textarea
              ref={textareaRef}
              rows={1}
              value={value}
              onChange={e => onChange(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={
                isTranscribing
                  ? "Transcribing your voice (faster-whisper)..."
                  : isUploading
                  ? "Uploading & indexing document..."
                  : attachments.length > 0
                  ? "Ask about attached files, request synthesis, or execute workflows..."
                  : "Ask OMNIACT to do anything..."
              }
              disabled={disabled || isStreaming || isUploading || isTranscribing}
              className="w-full bg-transparent resize-none focus:outline-none text-xs sm:text-sm text-[#0D1117] dark:text-[#F8FAFC] placeholder-[#94A3B8] dark:placeholder-[#64748B] max-h-36 leading-normal font-normal py-1"
            />
          )}
        </div>

        {/* Inline Right Control: [ Send ↑ ] */}
        <div className="flex-shrink-0 ml-1.5">
          {isRecording ? (
            <button
              onClick={stopRecording}
              className="p-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white shadow-xs transition-colors"
              title="Stop recording"
            >
              <StopCircle className="w-4 h-4" />
            </button>
          ) : (
            <button
              onClick={handleSubmit}
              disabled={disabled || (!value.trim() && attachments.length === 0) || isStreaming || isUploading || isTranscribing}
              title={isStreaming ? "Stop generation" : "Send (Enter)"}
              className={`p-2 rounded-xl transition-all ${
                (value.trim() || attachments.length > 0) && !isStreaming && !isUploading && !isTranscribing
                  ? 'bg-[#2563EB] hover:bg-[#1D4ED8] dark:bg-[#719CF5] dark:hover:bg-[#5889F3] text-white dark:text-[#101419] shadow-xs'
                  : 'bg-[#F1F5F9] dark:bg-[#28323F] text-[#94A3B8] dark:text-[#64748B] cursor-not-allowed'
              }`}
            >
              {isStreaming ? (
                <StopCircle className="w-4 h-4 animate-pulse text-amber-500" />
              ) : (
                <ArrowUp className="w-4 h-4 stroke-[2.5]" />
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
