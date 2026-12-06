import React from 'react';
import { Presentation, Mail, CheckSquare, Search, Sparkles, FileSpreadsheet, ArrowRight } from 'lucide-react';

interface PromptProps {
  onSelectPrompt: (prompt: string) => void;
}

export const PromptSuggestions: React.FC<PromptProps> = ({ onSelectPrompt }) => {
  const suggestionGroups = [
    {
      category: 'Synthesis & Research',
      items: [
        {
          icon: Presentation,
          label: 'Executive Deck',
          format: 'pptx',
          title: 'Generate an 8-slide executive PowerPoint on autonomous AI agents.',
          prompt: 'Create an 8-slide PowerPoint presentation on autonomous agent architectures and save as pptx.',
        },
        {
          icon: Search,
          label: 'Deep Research',
          format: 'web',
          title: 'Research recent multi-agent benchmark breakthroughs and draft a brief.',
          prompt: 'Research recent AI agent benchmarks, synthesize the findings, and prepare an executive summary.',
        },
      ],
    },
    {
      category: 'Enterprise Models & Email',
      items: [
        {
          icon: FileSpreadsheet,
          label: 'Financial Model',
          format: 'xlsx',
          title: 'Build a 12-month financial model in Excel with live formulas.',
          prompt: 'Create a 12-month financial model spreadsheet with SUM and growth formulas and save as xlsx.',
        },
        {
          icon: Mail,
          label: 'Gmail Audit',
          format: 'email',
          title: 'Review my unread Gmail messages and summarize key action items.',
          prompt: 'Show my latest Gmail messages, check for urgent replies, and summarize them.',
        },
      ],
    },
    {
      category: 'Autonomous Schedule & Voice',
      items: [
        {
          icon: CheckSquare,
          label: 'Daily Schedule',
          format: 'cron',
          title: 'Schedule a recurring daily briefing and calendar audit every morning.',
          prompt: 'Schedule a daily morning briefing automation every day at 8:00 AM.',
        },
        {
          icon: Sparkles,
          label: 'Multimodal Voice',
          format: 'voice',
          title: 'RN 7 day study plan ready panni save pannu (English / தமிழ் / Tanglish).',
          prompt: 'rn 7 day study plan ready panni save pannu',
        },
      ],
    },
  ];

  return (
    <div className="w-full select-none animate-in fade-in duration-300">
      {/* Category Clusters Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5 text-left">
        {suggestionGroups.map((group, gIdx) => (
          <div
            key={gIdx}
            className="flex flex-col space-y-2 p-3 rounded-xl bg-white/70 dark:bg-[#242D38]/60 border border-[#E2E8F0] dark:border-[#354252]/70 backdrop-blur-xs"
          >
            {/* Category header */}
            <div className="flex items-center justify-between px-1 pb-1 border-b border-[#E2E8F0]/80 dark:border-[#354252]/50">
              <span className="text-[10px] font-semibold uppercase tracking-[0.12em] text-[#8C959F] dark:text-[#8392A4]">
                {group.category}
              </span>
            </div>

            {/* Group action items */}
            <div className="flex flex-col space-y-1.5 flex-1">
              {group.items.map((item, iIdx) => {
                const Icon = item.icon;
                return (
                  <button
                    key={iIdx}
                    onClick={() => onSelectPrompt(item.prompt)}
                    className="group flex-1 text-left p-2.5 rounded-lg bg-white dark:bg-[#1B222B]/80 hover:bg-[#F1F5F9] dark:hover:bg-[#2E3A48] border border-[#E2E8F0] dark:border-[#354252]/60 hover:border-[#719CF5]/50 dark:hover:border-[#719CF5]/50 transition-all duration-150 flex flex-col justify-between"
                  >
                    <div className="flex items-center justify-between w-full mb-1.5">
                      <div className="flex items-center space-x-1.5">
                        <Icon className="w-3.5 h-3.5 text-[#2563EB] dark:text-[#719CF5]" />
                        <span className="text-[10.5px] font-semibold text-[#475569] dark:text-[#B1BDCA]">
                          {item.label}
                        </span>
                      </div>
                      <ArrowRight className="w-3 h-3 text-[#8C959F] dark:text-[#8392A4] group-hover:text-[#2563EB] dark:group-hover:text-[#719CF5] group-hover:translate-x-0.5 transition-all" />
                    </div>

                    <p className="text-[11.5px] text-[#0D1117] dark:text-[#F5F7FA] font-medium leading-snug line-clamp-2">
                      {item.title}
                    </p>
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
