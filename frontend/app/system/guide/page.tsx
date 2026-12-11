'use client';

import { useMemo } from 'react';
import Link from 'next/link';
import { useLanguage } from '@/contexts/LanguageContext';
import { Icon } from '@/components/Icon';

interface GuideSection {
  heading: string;
  description: string;
  points: string[];
  accent: string;
}

interface GuideStat {
  label: string;
  value: string;
  hint: string;
}

interface QuickAction {
  title: string;
  description: string;
  href: string;
  icon: string;
  accent: string;
}

interface WorkflowStep {
  title: string;
  description: string;
  badge: string;
}

export default function GuidePage() {
  const { t, language } = useLanguage();

  const sections: GuideSection[] = useMemo(
    () => [
      {
        heading: t('guide.pillars.foundation.title'),
        description: t('guide.pillars.foundation.description'),
        points: [
          t('guide.pillars.foundation.points.1'),
          t('guide.pillars.foundation.points.2'),
          t('guide.pillars.foundation.points.3'),
          t('guide.pillars.foundation.points.4'),
        ],
        accent: 'from-blue-500 to-indigo-500',
      },
      {
        heading: t('guide.pillars.rhythm.title'),
        description: t('guide.pillars.rhythm.description'),
        points: [
          t('guide.pillars.rhythm.points.1'),
          t('guide.pillars.rhythm.points.2'),
          t('guide.pillars.rhythm.points.3'),
          t('guide.pillars.rhythm.points.4'),
        ],
        accent: 'from-emerald-500 to-teal-500',
      },
      {
        heading: t('guide.pillars.optimization.title'),
        description: t('guide.pillars.optimization.description'),
        points: [
          t('guide.pillars.optimization.points.1'),
          t('guide.pillars.optimization.points.2'),
          t('guide.pillars.optimization.points.3'),
        ],
        accent: 'from-amber-500 to-orange-500',
      },
      {
        heading: t('guide.pillars.governance.title'),
        description: t('guide.pillars.governance.description'),
        points: [
          t('guide.pillars.governance.points.1'),
          t('guide.pillars.governance.points.2'),
          t('guide.pillars.governance.points.3'),
        ],
        accent: 'from-purple-500 to-fuchsia-500',
      },
    ],
    [t]
  );

  const stats: GuideStat[] = useMemo(
    () => [
      {
        label: t('guide.stats.sections'),
        value: String(sections.length).padStart(2, '0'),
        hint: t('guide.stats.sections_hint'),
      },
      {
        label: t('guide.stats.automation'),
        value: t('guide.stats.automation_value'),
        hint: t('guide.stats.automation_hint'),
      },
      {
        label: t('guide.stats.minutes'),
        value: t('guide.stats.minutes_value'),
        hint: t('guide.stats.minutes_hint'),
      },
    ],
    [sections.length, t]
  );

  const quickActions: QuickAction[] = useMemo(
    () => [
      {
        title: t('guide.quick_action.setup'),
        description: t('guide.quick_action.setup_hint'),
        href: '/dashboard',
        icon: 'rocket',
        accent: 'from-blue-600 to-indigo-600',
      },
      {
        title: t('guide.quick_action.budget'),
        description: t('guide.quick_action.budget_hint'),
        href: '/budget',
        icon: 'chart',
        accent: 'from-emerald-500 to-teal-500',
      },
      {
        title: t('guide.quick_action.notifications'),
        description: t('guide.quick_action.notifications_hint'),
        href: '/notifications',
        icon: 'notifications',
        accent: 'from-amber-500 to-orange-500',
      },
    ],
    [t]
  );

  const workflow: WorkflowStep[] = useMemo(
    () => [
      {
        title: t('guide.workflow.steps.1.title'),
        description: t('guide.workflow.steps.1.description'),
        badge: t('guide.workflow.steps.1.badge'),
      },
      {
        title: t('guide.workflow.steps.2.title'),
        description: t('guide.workflow.steps.2.description'),
        badge: t('guide.workflow.steps.2.badge'),
      },
      {
        title: t('guide.workflow.steps.3.title'),
        description: t('guide.workflow.steps.3.description'),
        badge: t('guide.workflow.steps.3.badge'),
      },
      {
        title: t('guide.workflow.steps.4.title'),
        description: t('guide.workflow.steps.4.description'),
        badge: t('guide.workflow.steps.4.badge'),
      },
    ],
    [t]
  );

  const developer = useMemo(
    () => ({
      title: t('guide.developer.title'),
      name: t('guide.developer.name'),
      role: t('guide.developer.role'),
      contact: t('guide.developer.contact'),
    }),
    [t]
  );

  return (
    <div className="bg-gray-50 min-h-screen">
      <div className="container mx-auto px-4 py-10 max-w-6xl space-y-12">
        {/* Hero Section */}
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 text-white p-10">
          <div className="absolute inset-0 opacity-20">
            <div className="absolute -top-32 -right-24 h-72 w-72 rounded-full bg-white/20 blur-3xl" />
            <div className="absolute -bottom-20 left-1/3 h-64 w-64 rounded-full bg-blue-400/20 blur-3xl" />
          </div>
          <div className="relative z-10 flex flex-col gap-8 lg:flex-row lg:items-start">
            <div className="flex-1">
              <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-2 text-sm font-semibold uppercase tracking-wide text-white/90">
                {t('guide.hero_badge')}
              </span>
              <h1 className="mt-6 text-4xl font-bold leading-tight lg:text-5xl">
                {t('guide.hero_title')}
              </h1>
              <p className="mt-4 max-w-2xl text-lg text-white/80">{t('guide.hero_subtitle')}</p>
              <div className="mt-8 flex flex-wrap gap-4">
                <Link
                  href="/dashboard"
                  className="rounded-xl bg-white px-6 py-3 font-semibold text-blue-700 shadow-lg transition-all duration-200 hover:shadow-xl"
                >
                  {t('guide.hero_primary_cta')}
                </Link>
                <Link
                  href="/reports"
                  className="rounded-xl border border-white/40 bg-white/10 px-6 py-3 font-semibold text-white transition-all duration-200 hover:bg-white/20"
                >
                  {t('guide.hero_secondary_cta')}
                </Link>
              </div>
            </div>
            <div className="w-full max-w-sm space-y-4 rounded-2xl border border-white/20 bg-white/10 p-6 backdrop-blur-sm">
              {stats.map((stat) => (
                <div key={stat.label} className="border-b border-white/15 pb-4 last:border-none last:pb-0">
                  <p className="text-sm text-white/70">{stat.label}</p>
                  <p className="mt-2 text-2xl font-semibold">{stat.value}</p>
                  <p className="mt-1 text-xs text-white/60">{stat.hint}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Quick Actions */}
        <section className="rounded-2xl border border-gray-100 bg-white shadow-lg">
          <div className="flex flex-col gap-6 border-b border-gray-100 px-6 py-6 md:flex-row md:items-center md:justify-between">
            <div>
              <h2 className="text-2xl font-semibold text-gray-900">{t('guide.quick_actions_title')}</h2>
              <p className="mt-2 max-w-2xl text-sm text-gray-500">{t('guide.quick_actions_subtitle')}</p>
            </div>
          </div>
          <div className="grid grid-cols-1 gap-6 p-6 md:grid-cols-3">
            {quickActions.map((action) => (
              <Link
                key={action.title}
                href={action.href}
                className="group flex gap-4 rounded-2xl border border-gray-100 bg-gradient-to-br from-white to-gray-50 p-5 text-left transition-all duration-200 hover:border-blue-200 hover:shadow-lg"
              >
                <Icon name={action.icon} className="h-6 w-6" />
                <div>
                  <p className="text-lg font-semibold text-gray-900 transition-colors group-hover:text-blue-700">
                    {action.title}
                  </p>
                  <p className="mt-2 text-sm text-gray-500">{action.description}</p>
                </div>
              </Link>
            ))}
          </div>
        </section>

        {/* Pillars */}
        <section className="grid grid-cols-1 gap-6">
          {sections.map((section, index) => (
            <article key={section.heading} className="overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-lg">
              <div className={`h-2 bg-gradient-to-r ${section.accent}`} aria-hidden="true" />
              <div className="p-6 md:p-8">
                <div className="mb-4 flex items-center gap-3">
                  <span className="text-sm font-semibold uppercase tracking-wide text-blue-600">
                    {String(index + 1).padStart(2, '0')}
                  </span>
                  <h2 className="text-2xl font-semibold text-gray-900">{section.heading}</h2>
                </div>
                <p className="mb-5 text-gray-600 leading-relaxed">{section.description}</p>
                <ul className="space-y-3">
                  {section.points.map((point) => (
                    <li key={point} className="flex items-start gap-3 text-gray-700 leading-relaxed">
                      <span className="mt-1 inline-flex h-2.5 w-2.5 flex-shrink-0 rounded-full bg-blue-500" />
                      <span>{point}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </article>
          ))}
        </section>

        {/* Workflow */}
        <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div className="rounded-2xl border border-gray-200 bg-white p-6 shadow-lg">
            <h2 className="text-2xl font-semibold text-gray-900">{t('guide.workflow.title')}</h2>
            <p className="mt-2 text-sm text-gray-600">{t('guide.workflow.subtitle')}</p>
            <div className="mt-6 space-y-4">
              {workflow.map((step, index) => (
                <div key={step.title} className="flex gap-4">
                  <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-full bg-blue-100 font-semibold text-blue-700">
                    {String(index + 1)}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-lg font-semibold text-gray-900">{step.title}</h3>
                      <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs font-semibold text-gray-600">
                        {step.badge}
                      </span>
                    </div>
                    <p className="mt-1 text-sm text-gray-600">{step.description}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-gray-200 bg-white p-6 shadow-lg">
            <h2 className="text-2xl font-semibold text-gray-900">{t('guide.checklists.title')}</h2>
            <p className="mt-2 text-sm text-gray-600">{t('guide.checklists.subtitle')}</p>
            <ul className="mt-4 space-y-3 text-sm text-gray-600">
              <li>{t('guide.checklists.items.1')}</li>
              <li>{t('guide.checklists.items.2')}</li>
              <li>{t('guide.checklists.items.3')}</li>
              <li>{t('guide.checklists.items.4')}</li>
              <li>{t('guide.checklists.items.5')}</li>
            </ul>
          </div>
        </section>

        {/* Developer */}
        <footer className="rounded-2xl border border-gray-200 bg-white p-6 shadow-lg">
          <div className="flex flex-col items-start gap-2 text-sm text-gray-600 md:flex-row md:items-center md:justify-between">
            <span className="font-semibold text-gray-900">{developer.title}</span>
            <div className="flex flex-col text-gray-700">
              <span>{developer.name}</span>
              <span>{developer.role}</span>
              <span>{developer.contact}</span>
            </div>
          </div>
        </footer>
      </div>
    </div>
  );
}

