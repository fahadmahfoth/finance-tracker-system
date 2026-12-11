'use client';

import { ReactNode, useEffect } from 'react';
import { Icon } from './Icon';

interface QuickPanelProps {
  isOpen: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
  widthClass?: string;
}

export default function QuickPanel({
  isOpen,
  title,
  onClose,
  children,
  widthClass = 'w-full max-w-md',
}: QuickPanelProps) {
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
    }
    return () => {
      document.body.style.overflow = '';
    };
  }, [isOpen]);

  if (!isOpen) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="absolute inset-0 bg-gray-900/50 backdrop-blur-sm" onClick={onClose} />
      <aside
        className={`${widthClass} relative h-full border-l border-gray-200 bg-white shadow-xl transition-transform duration-300 ease-out animate-slide-in`}
      >
        <div className="flex items-center justify-between border-b border-gray-200 px-6 py-4">
          <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full bg-gray-100 p-2 text-gray-500 transition-colors hover:bg-gray-200 hover:text-gray-700"
            aria-label="Close quick panel"
          >
            <Icon name="close" className="h-4 w-4" />
          </button>
        </div>
        <div className="h-[calc(100%-4rem)] overflow-y-auto px-6 py-4">{children}</div>
      </aside>
    </div>
  );
}
