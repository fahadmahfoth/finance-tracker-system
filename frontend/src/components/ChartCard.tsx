import { ReactNode } from 'react';

interface ChartCardProps {
  title: string;
  children: ReactNode;
  className?: string;
}

export default function ChartCard({ title, children, className = '' }: ChartCardProps) {
  return (
    <div className={`rounded-2xl border border-gray-100 bg-white p-6 shadow-lg ${className}`}>
      <h2 className="text-2xl font-semibold text-gray-900 mb-4">{title}</h2>
      <div className="w-full">{children}</div>
    </div>
  );
}

