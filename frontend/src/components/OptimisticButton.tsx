'use client';

import { ReactNode, useState } from 'react';

interface OptimisticButtonProps {
  onClick: () => Promise<void>;
  children: ReactNode;
  className?: string;
  disabled?: boolean;
  loadingText?: string;
  onSuccess?: () => void;
  onError?: (error: Error) => void;
}

export default function OptimisticButton({
  onClick,
  children,
  className = '',
  disabled = false,
  loadingText = 'Loading...',
  onSuccess,
  onError,
}: OptimisticButtonProps) {
  const [isLoading, setIsLoading] = useState(false);

  const handleClick = async () => {
    setIsLoading(true);
    try {
      await onClick();
      onSuccess?.();
    } catch (error) {
      onError?.(error as Error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <button
      onClick={handleClick}
      disabled={disabled || isLoading}
      className={`${className} ${isLoading ? 'opacity-75 cursor-wait' : ''}`}
    >
      {isLoading ? loadingText : children}
    </button>
  );
}

