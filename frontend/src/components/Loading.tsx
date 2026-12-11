'use client';

import { useLanguage } from '@/contexts/LanguageContext';

interface LoadingProps {
  fullScreen?: boolean;
  text?: string;
}

export default function Loading({ fullScreen = false, text }: LoadingProps) {
  const { t } = useLanguage();
  const message = text ?? t('common.loading');
  const content = (
    <div className="flex flex-col items-center justify-center space-y-4">
      <div className="relative">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 dark:border-blue-400"></div>
        <div className="absolute inset-0 animate-ping rounded-full h-12 w-12 border border-blue-600/30 dark:border-blue-400/30"></div>
      </div>
      {message && <p className="text-gray-600 dark:text-gray-400">{message}</p>}
    </div>
  );

  if (fullScreen) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900">
        {content}
      </div>
    );
  }

  return <div className="py-8">{content}</div>;
}

// Shimmer Effect Base Component
export function Shimmer({ className = '' }: { className?: string }) {
  return (
    <div className={`relative overflow-hidden ${className}`}>
      <div className="absolute inset-0 -translate-x-full animate-shimmer bg-gradient-to-r from-transparent via-white/60 to-transparent dark:via-white/10"></div>
    </div>
  );
}

// Enhanced Skeleton Loader Components with Shimmer
export function SkeletonCard() {
  return (
    <div className="bg-white dark:bg-gray-800 p-6 rounded-2xl shadow-lg ring-1 ring-gray-100 overflow-hidden relative">
      <Shimmer className="absolute inset-0" />
      <div className="relative z-10">
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded-lg w-3/4 mb-4"></div>
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded-lg w-1/2 mb-2"></div>
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded-lg w-2/3"></div>
      </div>
    </div>
  );
}

export function SkeletonHero() {
  return (
    <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-gray-200 via-gray-300 to-gray-200 dark:from-gray-800 dark:via-gray-700 dark:to-gray-800 p-8 shadow-2xl">
      <Shimmer className="absolute inset-0" />
      <div className="relative z-10 space-y-6">
        <div className="h-6 bg-white/30 dark:bg-white/10 rounded-full w-32"></div>
        <div className="h-12 bg-white/30 dark:bg-white/10 rounded-lg w-3/4"></div>
        <div className="h-6 bg-white/30 dark:bg-white/10 rounded-lg w-1/2"></div>
        <div className="grid gap-4 sm:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-20 bg-white/20 dark:bg-white/5 rounded-2xl"></div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function SkeletonSummaryCard() {
  return (
    <div className="rounded-2xl border border-gray-100 bg-white dark:bg-gray-800 p-5 shadow-lg overflow-hidden relative">
      <Shimmer className="absolute inset-0" />
      <div className="relative z-10">
        <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-1/2 mb-4"></div>
        <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-3/4 mb-2"></div>
        <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-1/3"></div>
      </div>
    </div>
  );
}

export function SkeletonTable() {
  return (
    <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-lg ring-1 ring-gray-100 overflow-hidden">
      <div className="relative">
        <Shimmer className="absolute inset-0" />
        <div className="relative z-10">
          <div className="h-12 bg-gray-200 dark:bg-gray-700"></div>
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="h-16 bg-gray-50 dark:bg-gray-900 border-t border-gray-200 dark:border-gray-700"></div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function SkeletonChart() {
  return (
    <div className="bg-white dark:bg-gray-800 p-6 rounded-2xl shadow-lg ring-1 ring-gray-100 overflow-hidden relative">
      <Shimmer className="absolute inset-0" />
      <div className="relative z-10">
        <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded-lg w-1/4 mb-4"></div>
        <div className="h-64 bg-gray-200 dark:bg-gray-700 rounded-xl"></div>
      </div>
    </div>
  );
}

export function SkeletonGrid({ cols = 3 }: { cols?: number }) {
  const gridCols = cols === 2 ? 'md:grid-cols-2' : cols === 3 ? 'md:grid-cols-2 lg:grid-cols-3' : cols === 4 ? 'md:grid-cols-2 lg:grid-cols-4' : 'md:grid-cols-2 lg:grid-cols-3';
  return (
    <div className={`grid grid-cols-1 ${gridCols} gap-6`}>
      {[1, 2, 3, 4, 5, 6].slice(0, cols).map((i) => (
        <SkeletonCard key={i} />
      ))}
    </div>
  );
}

export function SkeletonPage() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-10 space-y-10">
      <SkeletonHero />
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map((i) => (
          <SkeletonSummaryCard key={i} />
        ))}
      </div>
      <SkeletonGrid cols={3} />
    </div>
  );
}
