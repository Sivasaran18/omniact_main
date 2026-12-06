import React, { useState } from 'react';
import { ArrowRight, ChevronDown, Sparkles, Compass, X } from 'lucide-react';
import { OmniactLogo } from '../../components/brand/OmniactLogo';

interface ExhibitionHUDProps {
  currentRoom: number;
  totalRooms?: number;
  roomTitle: string;
  onLaunchApp: () => void;
  onJumpToRoom: (roomIndex: number) => void;
  scrollProgress?: number;
}

export const ExhibitionHUD: React.FC<ExhibitionHUDProps> = ({
  currentRoom,
  totalRooms = 6,
  roomTitle,
  onLaunchApp,
  onJumpToRoom,
  scrollProgress = 0,
}) => {
  const [navOpen, setNavOpen] = useState(false);

  const roomsList = [
    { num: '01', title: 'THE AWAKENING', desc: 'Neural particle sculpture & identity formation' },
    { num: '02', title: 'BEYOND ANSWERS', desc: 'The OMNIACT vision & editorial manifesto' },
    { num: '03', title: 'FROM THOUGHT TO ACTION', desc: 'Interactive workflow simulator & six use cases' },
    { num: '04', title: 'THE INTELLIGENCE SYSTEM', desc: 'Six-exhibit architectural capabilities' },
    { num: '05', title: 'POSSIBILITIES IN MOTION', desc: 'Seven horizontal real-world workflow journeys' },
    { num: '06', title: 'INTELLIGENCE, UNLOCKED', desc: 'Conclusion & workspace entrance' },
  ];

  const formattedRoomNum = String(currentRoom).padStart(2, '0');
  const formattedTotal = String(totalRooms).padStart(2, '0');

  return (
    <>
      <header className="fixed top-0 left-0 right-0 z-50 px-4 sm:px-8 py-3.5 flex items-center justify-between pointer-events-none select-none transition-all duration-300 bg-[#0A0D12]/80 backdrop-blur-md border-b border-[#354252]/30">
        {/* Top-Left: Brand Lockup */}
        <div
          onClick={() => onJumpToRoom(1)}
          className="pointer-events-auto flex items-center space-x-3 cursor-pointer group p-1 rounded-xl"
          title="OMNIACT — The Intelligence Exhibition"
        >
          <OmniactLogo size="sm" className="group-hover:scale-105 transition-transform" />
          <div className="flex flex-col">
            <div className="flex items-center space-x-1.5">
              <span className="font-bold text-sm tracking-[0.18em] text-[#F5F7FA]">
                OMNIACT
              </span>
              <span className="text-[8px] font-mono px-1 py-0.2 rounded bg-[#719CF5]/15 text-[#719CF5] border border-[#719CF5]/30 font-bold">
                EXHIBITION
              </span>
            </div>
            <span className="text-[9px] font-mono tracking-wider text-[#8392A4] uppercase hidden sm:inline">
              Intelligence Beyond Answers
            </span>
          </div>
        </div>

        {/* Top-Center: Live Room Indicator & Nav Pill */}
        <div className="pointer-events-auto relative">
          <button
            onClick={() => setNavOpen(!navOpen)}
            className="flex items-center space-x-2.5 px-3.5 py-1.5 rounded-full bg-[#171D25]/90 hover:bg-[#242D38] border border-[#354252]/80 backdrop-blur-md text-xs font-mono text-[#F5F7FA] shadow-card transition-all group"
            title="Click to view exhibition chapters"
          >
            <span className="w-1.5 h-1.5 rounded-full bg-[#719CF5] animate-pulse" />
            <span className="text-[#719CF5] font-semibold">{formattedRoomNum} / {formattedTotal}</span>
            <span className="text-[#354252]">—</span>
            <span className="text-[#B1BDCA] font-medium tracking-wide max-w-[140px] sm:max-w-[220px] truncate">
              {roomTitle}
            </span>
            <ChevronDown className={`w-3.5 h-3.5 text-[#8392A4] group-hover:text-white transition-transform duration-200 ${navOpen ? 'rotate-180' : ''}`} />
          </button>

          {/* Expandable Chapter Navigator Dropdown */}
          {navOpen && (
            <div className="absolute top-full mt-2 left-1/2 -translate-x-1/2 w-72 sm:w-80 p-2 rounded-2xl bg-[#171D25]/95 border border-[#354252] backdrop-blur-xl shadow-elevated animate-in fade-in slide-in-from-top-2 duration-150 z-50">
              <div className="px-3 py-2 border-b border-[#354252]/60 flex items-center justify-between">
                <span className="text-[10px] font-mono uppercase tracking-[0.12em] text-[#8392A4]">
                  Exhibition Chapters
                </span>
                <button
                  onClick={() => setNavOpen(false)}
                  className="p-1 text-[#8392A4] hover:text-white rounded-md"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>

              <div className="space-y-1 mt-1 max-h-72 overflow-y-auto">
                {roomsList.map((room, idx) => {
                  const isActive = currentRoom === idx + 1;
                  return (
                    <button
                      key={room.num}
                      onClick={() => {
                        onJumpToRoom(idx + 1);
                        setNavOpen(false);
                      }}
                      className={`w-full text-left p-2.5 rounded-xl transition-all flex items-start space-x-2.5 ${
                        isActive
                          ? 'bg-[#242D38] border border-[#719CF5]/40 text-white'
                          : 'hover:bg-[#1B222B] text-[#B1BDCA] hover:text-white'
                      }`}
                    >
                      <span className={`text-[11px] font-mono font-bold mt-0.5 ${isActive ? 'text-[#719CF5]' : 'text-[#8392A4]'}`}>
                        {room.num}
                      </span>
                      <div className="flex-1 min-w-0">
                        <p className="text-xs font-semibold tracking-tight truncate">
                          {room.title}
                        </p>
                        <p className="text-[10px] text-[#8392A4] truncate font-sans">
                          {room.desc}
                        </p>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        {/* Top-Right: Launch OMNIACT Primary CTA */}
        <div className="pointer-events-auto flex items-center space-x-2">
          <button
            onClick={onLaunchApp}
            className="group px-3.5 sm:px-4 py-1.5 sm:py-2 rounded-xl text-xs font-semibold bg-[#719CF5] hover:bg-[#5889F3] text-[#101419] shadow-glow-cobalt flex items-center space-x-1.5 transition-all hover:scale-105 active:scale-95"
            title="Enter OMNIACT Workspace"
          >
            <span>Launch OMNIACT</span>
            <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
          </button>
        </div>
      </header>

      {/* Subtle First-Frame Scroll Indicator (Fades out when scrolled) */}
      {scrollProgress < 0.04 && (
        <div className="fixed bottom-8 left-1/2 -translate-x-1/2 z-40 pointer-events-none text-center animate-in fade-in duration-500">
          <div className="flex flex-col items-center space-y-2">
            <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-[#8392A4]/80">
              Scroll to explore
            </span>
            <div className="w-4 h-7 rounded-full border border-[#8392A4]/40 flex items-start justify-center p-1">
              <span className="w-1 h-1.5 rounded-full bg-[#719CF5] animate-bounce" />
            </div>
          </div>
        </div>
      )}
    </>
  );
};

