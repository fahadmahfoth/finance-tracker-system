interface ProgressBarProps {
  progress: number;
  className?: string;
}

export default function ProgressBar({ progress, className = '' }: ProgressBarProps) {
  const percentage = Math.min(100, Math.max(0, progress));
  
  return (
    <div className={`w-full bg-gray-200 rounded-full h-2 ${className}`}>
      <div
        className={`h-2 rounded-full transition-all ${
          percentage >= 100 ? 'bg-green-600' :
          percentage >= 75 ? 'bg-blue-600' :
          percentage >= 50 ? 'bg-yellow-500' :
          'bg-red-500'
        }`}
        style={{ width: `${percentage}%` }}
      />
    </div>
  );
}

