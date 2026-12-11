'use client';

import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect, useMemo, useState } from 'react';
import { authAPI } from '@/lib/api';
import { useLanguage } from '@/contexts/LanguageContext';
import LanguageToggle from './LanguageToggle';
import { Icon } from './Icon';

interface NavLinkItem {
  href: string;
  label: string;
  icon: string;
  roles?: Array<'owner' | 'member'>;
}

interface NavSection {
  title: string;
  items: NavLinkItem[];
}

export default function Navigation() {
  const pathname = usePathname();
  const router = useRouter();
  const { t, dir } = useLanguage();
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isSidebarOpen, setSidebarOpen] = useState(false);
  const [userRole, setUserRole] = useState<'owner' | 'member'>('member');

  const navSections: NavSection[] = useMemo(
    () => [
      {
        title: t('nav.group_overview'),
        items: [
          { href: '/system/dashboard', label: t('nav.dashboard'), icon: 'dashboard' },
          { href: '/system/analytics', label: t('nav.analytics'), icon: 'analytics', roles: ['owner'] },
        ],
      },
      {
        title: t('nav.group_financials'),
        items: [
          { href: '/system/income', label: t('nav.income'), icon: 'income' },
          { href: '/system/expenses', label: t('nav.expenses'), icon: 'expenses' },
          { href: '/system/budget', label: t('nav.budget'), icon: 'budget' },
          { href: '/debts', label: t('nav.debts'), icon: 'debts' },
          { href: '/subscriptions', label: t('nav.subscriptions'), icon: 'subscriptions' },
          { href: '/assets', label: t('nav.assets'), icon: 'assets' },
          { href: '/system/invoices', label: t('nav.invoices'), icon: 'invoices', roles: ['owner'] },
        ],
      },
      {
        title: t('nav.group_planning'),
        items: [
          { href: '/system/projects', label: t('nav.projects'), icon: 'reports' },
          { href: '/system/goals', label: t('nav.goals'), icon: 'goals' },
          { href: '/system/reports', label: t('nav.reports'), icon: 'reports', roles: ['owner'] },
        ],
      },
      {
        title: t('nav.group_ai'),
        items: [
          { href: '/system/ai/behavior', label: t('nav.ai_behavior'), icon: 'ai-behavior' },
          { href: '/system/ai/recommendations', label: t('nav.ai_recommendations'), icon: 'ai-recommendations' },
          { href: '/system/admin/reports', label: t('nav.admin_reports'), icon: 'admin-reports', roles: ['owner'] },
        ],
      },
      {
        title: t('nav.group_support'),
        items: [
          { href: '/system/notifications', label: t('nav.notifications'), icon: 'notifications' },
          { href: '/system/profile', label: t('nav.profile'), icon: 'profile' },
          { href: '/system/guide', label: t('nav.guide'), icon: 'guide' },
        ],
      },
      {
        title: t('nav.group_data') || 'Data Management',
        items: [
          { href: '/system/data/export', label: t('nav.export_data') || 'Export Data', icon: 'export' },
          { href: '/system/data/import', label: t('nav.import_data') || 'Import Data', icon: 'import' },
        ],
      },
    ],
    [t]
  );

  useEffect(() => {
    const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
    setIsAuthenticated(Boolean(token));
    if (typeof window !== 'undefined') {
      const storedRole = localStorage.getItem('user_role');
      if (storedRole === 'owner' || storedRole === 'member') {
        setUserRole(storedRole);
      }
    }
  }, [pathname]);

  useEffect(() => {
    if (isSidebarOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
    }

    return () => {
      document.body.style.overflow = '';
    };
  }, [isSidebarOpen]);

  useEffect(() => {
    setSidebarOpen(false);
  }, [pathname]);

  const handleLogout = () => {
    authAPI.logout();
    setIsAuthenticated(false);
    setSidebarOpen(false);
    if (typeof window !== 'undefined') {
      localStorage.removeItem('user_role');
    }
    router.push('/auth/login');
  };

  if (!isAuthenticated || pathname === '/auth/login' || pathname === '/auth/register' || pathname === '/') {
    return null;
  }

  const renderNavLinks = () => (
    <nav className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
      {navSections.map((section) => {
        const visibleItems = section.items.filter(
          (item) => !item.roles || item.roles.includes(userRole)
        );

        if (!visibleItems.length) {
          return null;
        }

  return (
          <div key={section.title} className="space-y-2">
            <p className="px-4 text-xs font-semibold uppercase tracking-wide text-gray-400">
              {section.title}
            </p>
            {visibleItems.map((link) => {
              const isActive = pathname === link.href || pathname.startsWith(`${link.href}/`);
              return (
              <Link
                key={link.href}
                href={link.href}
                  className={`group flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition-all duration-200 ${
                    isActive
                      ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-lg'
                      : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                }`}
              >
                  <Icon name={link.icon} className="h-5 w-5 shrink-0" />
                  <span>{link.label}</span>
                  {isActive && <span className="ml-auto h-2 w-2 rounded-full bg-white/80" />}
              </Link>
              );
            })}
          </div>
        );
      })}
    </nav>
  );

  return (
    <>
      <button
        type="button"
        aria-label={isSidebarOpen ? t('nav.close_menu') : t('nav.menu')}
        onClick={() => setSidebarOpen((prev) => !prev)}
        className="fixed left-4 top-4 z-40 inline-flex items-center justify-center rounded-xl bg-white/80 p-3 shadow-lg backdrop-blur transition hover:bg-white lg:hidden"
      >
        <Icon name={isSidebarOpen ? 'close' : 'menu'} className="h-6 w-6 text-gray-700" />
      </button>

      {isSidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-gray-900/50 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={`fixed inset-y-0 ${
          dir === 'rtl' ? 'right-0' : 'left-0'
        } z-40 flex w-72 transform flex-col border border-gray-200 bg-white/95 shadow-2xl backdrop-blur transition-transform duration-300 lg:sticky lg:top-0 lg:h-screen lg:flex-shrink-0 lg:border-r lg:shadow-none lg:backdrop-blur-0 lg:translate-x-0 ${
          isSidebarOpen ? 'translate-x-0' : dir === 'rtl' ? 'translate-x-full' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between border-b border-gray-100 px-6 py-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-blue-500">Fintrac</p>
            <p className="text-xl font-bold text-gray-900">{t('nav.dashboard')}</p>
          </div>
          <div className="hidden rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-600 lg:block">
            {t('nav.menu')}
          </div>
        </div>

        {renderNavLinks()}

        <div className="border-t border-gray-100 px-6 py-5">
          <div className="flex items-center justify-between">
            <button
              onClick={handleLogout}
              className="inline-flex items-center gap-2 rounded-xl bg-red-50 px-4 py-2 text-sm font-semibold text-red-600 transition hover:bg-red-100"
            >
              <Icon name="logout" className="h-4 w-4" />
              <span>{t('nav.logout')}</span>
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}
