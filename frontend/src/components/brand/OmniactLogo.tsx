import React from 'react';

interface LogoProps {
  className?: string;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  variant?: 'light' | 'dark' | 'color';
}

export const OmniactLogo: React.FC<LogoProps> = ({
  className = '',
  size = 'md',
}) => {
  const sizeMap = {
    sm: 'w-6 h-6',
    md: 'w-8 h-8',
    lg: 'w-10 h-10',
    xl: 'w-14 h-14',
  };

  return (
    <div
      className={`relative inline-flex items-center justify-center rounded-xl bg-gradient-to-b from-[#18191B] to-[#252830] dark:from-[#1E212B] dark:to-[#12141A] shadow-2xs ring-1 ring-black/10 dark:ring-white/10 select-none overflow-hidden transition-all duration-200 ${sizeMap[size]} ${className}`}
    >
      {/* Subtle ambient core glow */}
      <span className="absolute inset-0 bg-radial-gradient from-blue-500/20 via-transparent to-transparent pointer-events-none" />

      <svg
        viewBox="0 0 24 24"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="w-[62%] h-[62%] text-white relative z-10"
      >
        {/* Outer Precision Diamond Architecture */}
        <path
          d="M12 2.5L21 12L12 21.5L3 12L12 2.5Z"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinejoin="round"
        />
        {/* Central Core Action Focus */}
        <circle cx="12" cy="12" r="2.8" fill="#2563EB" />
        {/* Converging Orthogonal Rays */}
        <path
          d="M12 6.5V9M12 15V17.5M6.5 12H9M15 12H17.5"
          stroke="currentColor"
          strokeWidth="1.35"
          strokeLinecap="round"
        />
      </svg>
    </div>
  );
};
