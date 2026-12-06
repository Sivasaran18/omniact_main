/**
 * SplashFallback.tsx
 * High-elegance fallback presentation when WebGL is unsupported or user prefers reduced motion.
 */

import React, { useEffect } from 'react';
import { motion } from 'framer-motion';

interface SplashFallbackProps {
  onComplete: () => void;
  reason?: 'reduced-motion' | 'webgl-unavailable';
}

export const SplashFallback: React.FC<SplashFallbackProps> = ({ onComplete, reason }) => {
  useEffect(() => {
    const timer = setTimeout(() => {
      onComplete();
    }, reason === 'reduced-motion' ? 900 : 1800);

    return () => clearTimeout(timer);
  }, [onComplete, reason]);

  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-[#07080B] text-white">
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
        className="flex flex-col items-center space-y-4"
      >
        <h1 className="text-4xl md:text-5xl font-semibold tracking-[0.28em] text-[#F3F4F6] font-sans">
          OMNIACT
        </h1>
        <p className="text-xs uppercase tracking-[0.32em] text-[#9CA3AF] font-medium">
          Intelligence Beyond Answers
        </p>
      </motion.div>

      <button
        onClick={onComplete}
        className="absolute bottom-8 right-8 text-[11px] font-medium tracking-widest uppercase text-[#6B7280] hover:text-[#E5E7EB] transition-colors"
      >
        Skip intro
      </button>
    </div>
  );
};

