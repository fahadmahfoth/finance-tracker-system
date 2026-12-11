'use client';

import Link from 'next/link';
import { useLanguage } from '@/contexts/LanguageContext';

const footerLinks = [
  { href: '/dashboard', key: 'footer.link_dashboard' },
  { href: '/reports', key: 'footer.link_reports' },
  { href: '/analytics', key: 'footer.link_analytics' },
  { href: '/guide', key: 'footer.link_guide' },
];

export default function Footer() {
  const { t, dir } = useLanguage();
  const year = new Date().getFullYear();

  return (
    <footer className="border-t border-gray-200 bg-white/90 backdrop-blur-sm">
      <div className="mx-auto w-full max-w-6xl px-4 py-10">
        <div className={`flex flex-col gap-10 lg:flex-row ${dir === 'rtl' ? 'lg:items-start' : 'lg:items-start'}`}>
          <div className="flex-1">
            <div className="flex items-center gap-3">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 text-lg font-semibold text-white">
                FT
              </span>
              <div>
                <p className="text-sm font-semibold uppercase tracking-widest text-blue-500">
                  {t('footer.brand_title')}
                </p>
                <h2 className="text-2xl font-bold text-gray-900">Finance Tracker</h2>
              </div>
            </div>
            <p className="mt-4 max-w-md text-sm text-gray-600 leading-relaxed">
              {t('footer.tagline')}
            </p>
          </div>

          <div className="flex flex-1 flex-wrap gap-10">
            <div className="min-w-[180px]">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
                {t('footer.links_title')}
              </h3>
              <ul className="mt-4 space-y-3 text-sm text-gray-600">
                {footerLinks.map((link) => (
                  <li key={link.key}>
                    <Link
                      href={link.href}
                      className="transition-colors duration-200 hover:text-blue-600"
                    >
                      {t(link.key)}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>

            <div className="min-w-[220px]">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
                {t('footer.contact_title')}
              </h3>
              <ul className="mt-4 space-y-3 text-sm text-gray-600">
                <li>{t('footer.contact_support')}</li>
                <li>
                  <a
                    href="mailto:support@example.com"
                    className="transition-colors duration-200 hover:text-blue-600"
                  >
                    support@example.com
                  </a>
                </li>
                <li>{t('footer.contact_hours')}</li>
              </ul>
            </div>

            <div className="min-w-[220px]">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
                {t('footer.language_title')}
              </h3>
              <p className="mt-4 text-sm text-gray-600 leading-relaxed">
                {t('footer.language_notice')}
              </p>
            </div>
          </div>
        </div>

        <div className="mt-10 flex flex-col gap-3 border-t border-gray-100 pt-6 text-sm text-gray-500 lg:flex-row lg:items-center lg:justify-between">
          <p>© {year} Finance Tracker. {t('footer.rights')}</p>
          <div className="flex flex-wrap gap-4 text-sm">
            <span>{t('footer.developed_by')}</span>
            <span className="text-gray-400">•</span>
            <span>{t('footer.version')}</span>
          </div>
        </div>
      </div>
    </footer>
  );
}
