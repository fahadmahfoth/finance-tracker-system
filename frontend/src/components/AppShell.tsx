'use client';

import { ReactNode, useEffect, useMemo, useState } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { useLanguage } from '@/contexts/LanguageContext';
import Navigation from './Navigation';
import Footer from './Footer';
import LanguageToggle from './LanguageToggle';
import ThemeToggle from './ThemeToggle';

export default function AppShell({ children }: { children: ReactNode }) {
  const { dir } = useLanguage();
  const pathname = usePathname();
  const router = useRouter();
  const [sidebarVisible, setSidebarVisible] = useState(false);

  useEffect(() => {
    const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
    const authPages = ['/auth/login', '/auth/register'];
    const isLandingPage = pathname === '/';
    setSidebarVisible(Boolean(token) && !authPages.includes(pathname) && !isLandingPage);
  }, [pathname]);

  const handleLogoClick = () => {
    if (pathname.startsWith('/auth/')) {
      router.push('/system/dashboard');
    } else if (pathname.startsWith('/system/')) {
      router.push('/system/dashboard');
    } else {
      router.push('/');
    }
  };

  return (
    <div className="flex min-h-screen" dir={dir}>
      {sidebarVisible && <Navigation />}
      <div className="flex flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-gray-200 bg-white/80 backdrop-blur">
          <div className="mx-auto flex w-full max-w-6xl items-center justify-between px-4 py-3">
            <button
              type="button"
              onClick={handleLogoClick}
              className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-gray-500 transition-colors hover:text-gray-900"
            >
              <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-r from-blue-600 to-indigo-600 text-white">
                FT
              </span>
              <span>Finance Tracker</span>
            </button>
            <div className="flex items-center gap-2">
              <ThemeToggle />
              <LanguageToggle />
            </div>
          </div>
        </header>
        <main className="flex-1 overflow-x-hidden pt-6 lg:pt-8">{children}</main>
        <Footer />
      </div>
    </div>
  );
}
