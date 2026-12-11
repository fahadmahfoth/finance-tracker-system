'use client';

import { useLanguage } from '@/contexts/LanguageContext';
import { Icon } from './Icon';

export default function LanguageToggle() {
  const { language, setLanguage } = useLanguage();

  const toggleLanguage = () => {
    setLanguage(language === 'ar' ? 'en' : 'ar');
  };

  return (
    <button
      onClick={toggleLanguage}
      className="px-4 py-2 rounded-lg bg-gray-100 hover:bg-gray-200 transition-colors duration-200 font-semibold text-gray-700 flex items-center gap-2"
      aria-label="Toggle language"
    >
      <Icon name="language" className="h-5 w-5" />
      <span>{language === 'ar' ? 'العربية' : 'English'}</span>
    </button>
  );
}

