'use client';

import Link from 'next/link';
import { useLanguage } from '@/contexts/LanguageContext';
import LanguageToggle from '@/components/LanguageToggle';
import { Icon } from '@/components/Icon';
import { useEffect, useRef, useState } from 'react';

export default function LandingPage() {
  const { t, dir } = useLanguage();
  const [isVisible, setIsVisible] = useState<Record<string, boolean>>({});
  const sectionsRef = useRef<Record<string, HTMLElement | null>>({});

  useEffect(() => {
    const observerOptions = {
      root: null,
      rootMargin: '0px',
      threshold: 0.1,
    };

    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const id = entry.target.getAttribute('data-section-id');
          if (id) {
            setIsVisible((prev) => ({ ...prev, [id]: true }));
          }
        }
      });
    }, observerOptions);

    Object.values(sectionsRef.current).forEach((section) => {
      if (section) observer.observe(section);
    });

    return () => {
      Object.values(sectionsRef.current).forEach((section) => {
        if (section) observer.unobserve(section);
      });
    };
  }, []);

  const features = [
    {
      icon: 'goals',
      title: t('landing.feature_goals_title'),
      description: t('landing.feature_goals_desc'),
      details: t('landing.feature_goals_details'),
      gradient: 'from-purple-500 to-pink-500',
      delay: 0,
    },
    {
      icon: 'money',
      title: t('landing.feature_income_title'),
      description: t('landing.feature_income_desc'),
      details: t('landing.feature_income_details'),
      gradient: 'from-green-500 to-emerald-500',
      delay: 100,
    },
    {
      icon: 'invoices',
      title: t('landing.feature_expenses_title'),
      description: t('landing.feature_expenses_desc'),
      details: t('landing.feature_expenses_details'),
      gradient: 'from-red-500 to-orange-500',
      delay: 200,
    },
    {
      icon: 'trend-up',
      title: t('landing.feature_budget_title'),
      description: t('landing.feature_budget_desc'),
      details: t('landing.feature_budget_details'),
      gradient: 'from-blue-500 to-cyan-500',
      delay: 300,
    },
    {
      icon: 'chart',
      title: t('landing.feature_analytics_title'),
      description: t('landing.feature_analytics_desc'),
      details: t('landing.feature_analytics_details'),
      gradient: 'from-indigo-500 to-purple-500',
      delay: 400,
    },
    {
      icon: 'document',
      title: t('landing.feature_reports_title'),
      description: t('landing.feature_reports_desc'),
      details: t('landing.feature_reports_details'),
      gradient: 'from-teal-500 to-green-500',
      delay: 500,
    },
    {
      icon: 'debts',
      title: t('landing.feature_invoices_title'),
      description: t('landing.feature_invoices_desc'),
      details: t('landing.feature_invoices_details'),
      gradient: 'from-yellow-500 to-orange-500',
      delay: 600,
    },
    {
      icon: 'globe',
      title: t('landing.feature_currencies_title'),
      description: t('landing.feature_currencies_desc'),
      details: t('landing.feature_currencies_details'),
      gradient: 'from-pink-500 to-rose-500',
      delay: 700,
    },
  ];

  const benefits = [
    {
      icon: 'zap',
      title: t('landing.benefit_speed_title'),
      description: t('landing.benefit_speed_desc'),
      color: 'text-yellow-500',
      delay: 0,
    },
    {
      icon: 'security',
      title: t('landing.benefit_security_title'),
      description: t('landing.benefit_security_desc'),
      color: 'text-green-500',
      delay: 150,
    },
    {
      icon: 'mobile',
      title: t('landing.benefit_accessibility_title'),
      description: t('landing.benefit_accessibility_desc'),
      color: 'text-blue-500',
      delay: 300,
    },
    {
      icon: 'design',
      title: t('landing.benefit_customization_title'),
      description: t('landing.benefit_customization_desc'),
      color: 'text-purple-500',
      delay: 450,
    },
  ];

  const steps = [
    {
      number: '01',
      title: t('landing.step_1_title'),
      description: t('landing.step_1_desc'),
      icon: 'user',
      delay: 0,
    },
    {
      number: '02',
      title: t('landing.step_2_title'),
      description: t('landing.step_2_desc'),
      icon: 'note',
      delay: 200,
    },
    {
      number: '03',
      title: t('landing.step_3_title'),
      description: t('landing.step_3_desc'),
      icon: 'chart',
      delay: 400,
    },
    {
      number: '04',
      title: t('landing.step_4_title'),
      description: t('landing.step_4_desc'),
      icon: 'goals',
      delay: 600,
    },
  ];

  const faqs = [
    {
      question: t('landing.faq_1_question'),
      answer: t('landing.faq_1_answer'),
      delay: 0,
    },
    {
      question: t('landing.faq_2_question'),
      answer: t('landing.faq_2_answer'),
      delay: 100,
    },
    {
      question: t('landing.faq_3_question'),
      answer: t('landing.faq_3_answer'),
      delay: 200,
    },
    {
      question: t('landing.faq_4_question'),
      answer: t('landing.faq_4_answer'),
      delay: 300,
    },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 bg-white/80 backdrop-blur-xl border-b border-gray-200/50 shadow-sm transition-all duration-300">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-20">
            <div className="flex items-center space-x-3 rtl:space-x-reverse">
              <div className="relative">
                <div className="absolute inset-0 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-xl blur-lg opacity-50 animate-pulse"></div>
                <div className="relative w-12 h-12 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-xl flex items-center justify-center shadow-lg transform hover:scale-110 transition-transform duration-300">
                  <svg className="w-7 h-7 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
              </div>
              <div>
                <span className="text-2xl font-extrabold bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 bg-clip-text text-transparent">
                  {t('landing.app_name')}
                </span>
                <p className="text-xs text-gray-500 font-medium hidden sm:block">Financial Management System</p>
              </div>
            </div>
            <div className="flex items-center space-x-3 rtl:space-x-reverse">
              <LanguageToggle />
              <Link
                href="/support"
                className="hidden sm:block px-5 py-2.5 text-gray-700 hover:text-gray-900 font-semibold transition-all duration-200 hover:bg-gray-100 rounded-lg"
              >
                {t('landing.support_project')}
              </Link>
              <Link
                href="/auth/login"
                className="hidden sm:block px-5 py-2.5 text-gray-700 hover:text-gray-900 font-semibold transition-all duration-200 hover:bg-gray-100 rounded-lg"
              >
                {t('landing.login')}
              </Link>
              <Link
                href="/auth/register"
                className="px-6 py-2.5 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-xl hover:from-blue-700 hover:to-indigo-700 transition-all shadow-lg hover:shadow-xl font-semibold transform hover:scale-105 duration-200"
              >
                {t('landing.get_started')}
              </Link>
            </div>
          </div>
        </div>
      </header>

      {/* Free Period Banner */}
      <div className="fixed top-20 left-0 right-0 z-40 bg-gradient-to-r from-emerald-500 via-green-500 to-teal-500 text-white py-2.5 text-center shadow-lg animate-slide-down">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <p className="text-sm sm:text-base font-bold animate-pulse">
            <Icon name="gift" className="h-5 w-5 inline" /> {t('landing.free_banner')} • {t('landing.open_source_badge')} • <Link href={t('landing.support_link')} className="underline hover:no-underline font-extrabold">{t('landing.support_project')}</Link>
          </p>
        </div>
      </div>

      {/* Hero Section */}
      <section className="relative pt-32 pb-20 sm:pt-40 sm:pb-28 overflow-hidden">
        {/* Background Decorations */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute -top-40 -right-40 w-80 h-80 bg-gradient-to-br from-blue-400/20 to-indigo-400/20 rounded-full blur-3xl animate-float"></div>
          <div className="absolute top-60 -left-40 w-80 h-80 bg-gradient-to-br from-purple-400/20 to-pink-400/20 rounded-full blur-3xl animate-float-delayed"></div>
        </div>
        
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center animate-fade-in-up">
            <div className="flex flex-wrap items-center justify-center gap-3 mb-8">
              <div className="inline-flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-blue-100 to-indigo-100 text-blue-800 rounded-full text-sm font-bold shadow-lg border border-blue-200/50 animate-scale-in">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-600 opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-blue-600"></span>
                </span>
                {t('landing.hero_badge')}
              </div>
              <div className="inline-flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-green-100 to-emerald-100 text-green-800 rounded-full text-sm font-bold shadow-lg border border-green-200/50 animate-scale-in">
                {t('landing.open_source_badge')}
              </div>
            </div>
            
            <h1 className="text-5xl sm:text-6xl md:text-7xl lg:text-8xl font-extrabold text-gray-900 mb-6 leading-tight tracking-tight animate-fade-in-up-delayed">
              <span className="block">{t('landing.hero_title')}</span>
              <span className="block mt-2 text-transparent bg-clip-text bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 animate-gradient">
                {t('landing.hero_title_highlight')}
              </span>
            </h1>
            
            <p className="text-lg sm:text-xl md:text-2xl text-gray-600 mb-6 max-w-4xl mx-auto leading-relaxed font-medium animate-fade-in-up-delayed-2">
              {t('landing.hero_subtitle')}
            </p>
            <p className="text-base sm:text-lg text-gray-500 mb-10 max-w-3xl mx-auto leading-relaxed animate-fade-in-up-delayed-2">
              {t('landing.open_source_desc')} <Link href={t('landing.support_link')} className="text-blue-600 hover:text-blue-700 font-semibold underline">{t('landing.support_project')}</Link>
            </p>
            
            <div className="flex flex-col sm:flex-row gap-4 justify-center items-center mb-10 animate-fade-in-up-delayed-3">
              <Link
                href="/auth/register"
                className="group relative px-10 py-5 bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 text-white rounded-2xl hover:from-blue-700 hover:via-indigo-700 hover:to-purple-700 transition-all shadow-2xl hover:shadow-blue-500/50 font-bold text-lg transform hover:scale-105 duration-300 overflow-hidden"
              >
                <span className="absolute inset-0 bg-gradient-to-r from-white/0 via-white/20 to-white/0 translate-x-[-200%] group-hover:translate-x-[200%] transition-transform duration-1000"></span>
                <span className="relative flex items-center gap-2">
                  {t('landing.cta_primary')}
                  <Icon name="arrow-right" className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </span>
              </Link>
              <Link
                href="/auth/login"
                className="px-10 py-5 bg-white text-gray-700 rounded-2xl hover:bg-gray-50 transition-all shadow-xl border-2 border-gray-200 hover:border-gray-300 font-bold text-lg transform hover:scale-105 duration-300"
              >
                {t('landing.cta_secondary')}
              </Link>
            </div>
            
            <div className="flex flex-wrap items-center justify-center gap-6 text-sm text-gray-500 animate-fade-in-up-delayed-4">
              {t('landing.hero_note').split('•').map((note, index) => (
                <div key={index} className="flex items-center gap-2">
                  <Icon name="success" className="w-5 h-5 text-green-500" />
                  <span className="font-semibold">{note.replace('✓', '').trim()}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Stats Section */}
      <section 
        ref={(el) => { sectionsRef.current['stats'] = el; }}
        data-section-id="stats"
        className={`relative py-16 sm:py-20 transition-all duration-1000 ${isVisible['stats'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6 sm:gap-8">
            {[
              { value: '100%', label: t('landing.stat_secure'), color: 'from-blue-500 to-cyan-500', icon: 'security' },
              { value: '24/7', label: t('landing.stat_available'), color: 'from-indigo-500 to-purple-500', icon: 'clock' },
              { value: '∞', label: t('landing.stat_unlimited'), color: 'from-purple-500 to-pink-500', icon: 'infinity' },
              { value: '0$', label: t('landing.stat_free'), color: 'from-green-500 to-emerald-500', icon: 'money' },
            ].map((stat, index) => (
              <div
                key={index}
                className={`group relative bg-white/80 backdrop-blur-sm rounded-2xl p-6 sm:p-8 shadow-lg hover:shadow-2xl transition-all duration-500 border border-gray-100 hover:-translate-y-2 animate-scale-in`}
                style={{ animationDelay: `${index * 100}ms` }}
              >
                <div className={`absolute inset-0 bg-gradient-to-br ${stat.color} opacity-0 group-hover:opacity-5 rounded-2xl transition-opacity duration-300`}></div>
                <div className="relative text-center">
                  <div className="mb-3 flex justify-center transform group-hover:scale-110 group-hover:rotate-12 transition-transform duration-300"><Icon name={stat.icon} className="h-8 w-8" /></div>
                  <div className={`text-4xl sm:text-5xl md:text-6xl font-extrabold bg-gradient-to-r ${stat.color} bg-clip-text text-transparent mb-2 transform group-hover:scale-110 transition-transform duration-300`}>
                    {stat.value}
                  </div>
                  <div className="text-gray-600 text-sm sm:text-base font-semibold">{stat.label}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section 
        ref={(el) => { sectionsRef.current['features'] = el; }}
        data-section-id="features"
        className={`relative py-20 sm:py-28 bg-white/50 transition-all duration-1000 ${isVisible['features'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className={`text-center mb-16 sm:mb-20 transition-all duration-1000 delay-200 ${isVisible['features'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>
            <h2 className="text-4xl sm:text-5xl md:text-6xl font-extrabold text-gray-900 mb-6">
              {t('landing.features_title')}
            </h2>
            <p className="text-xl sm:text-2xl text-gray-600 max-w-3xl mx-auto font-medium">
              {t('landing.features_subtitle')}
            </p>
          </div>
          
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 sm:gap-8">
            {features.map((feature, index) => (
              <div
                key={index}
                className={`group relative bg-white rounded-3xl p-6 sm:p-8 shadow-xl hover:shadow-2xl transition-all duration-700 border border-gray-100 hover:-translate-y-3 overflow-hidden animate-fade-in-up`}
                style={{ 
                  animationDelay: `${feature.delay}ms`,
                  transitionDelay: `${feature.delay}ms`
                }}
              >
                {/* Gradient Background on Hover */}
                <div className={`absolute inset-0 bg-gradient-to-br ${feature.gradient} opacity-0 group-hover:opacity-5 transition-opacity duration-500`}></div>
                
                {/* Icon */}
                <div className="relative mb-6">
                  <div className={`inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-br ${feature.gradient} shadow-lg group-hover:scale-110 group-hover:rotate-6 transition-all duration-500`}>
                    <Icon name={feature.icon} className="h-8 w-8 text-white transform group-hover:scale-110 transition-transform duration-300" />
                  </div>
                </div>
                
                {/* Content */}
                <h3 className="text-xl sm:text-2xl font-bold text-gray-900 mb-3 group-hover:text-transparent group-hover:bg-clip-text group-hover:bg-gradient-to-r group-hover:from-blue-600 group-hover:to-indigo-600 transition-all duration-300">
                  {feature.title}
                </h3>
                <p className="text-gray-600 mb-4 text-sm sm:text-base leading-relaxed font-medium">
                  {feature.description}
                </p>
                <p className="text-gray-500 text-xs sm:text-sm leading-relaxed">
                  {feature.details}
                </p>
                
                {/* Decorative Element */}
                <div className={`absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r ${feature.gradient} transform scale-x-0 group-hover:scale-x-100 transition-transform duration-500`}></div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Benefits Section */}
      <section 
        ref={(el) => { sectionsRef.current['benefits'] = el; }}
        data-section-id="benefits"
        className={`relative py-20 sm:py-28 transition-all duration-1000 ${isVisible['benefits'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className={`text-center mb-16 sm:mb-20 transition-all duration-1000 delay-200 ${isVisible['benefits'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>
            <h2 className="text-4xl sm:text-5xl md:text-6xl font-extrabold text-gray-900 mb-6">
              {t('landing.benefits_title')}
            </h2>
            <p className="text-xl sm:text-2xl text-gray-600 max-w-3xl mx-auto font-medium">
              {t('landing.benefits_subtitle')}
            </p>
          </div>
          
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 sm:gap-8">
            {benefits.map((benefit, index) => (
              <div
                key={index}
                className={`relative group bg-gradient-to-br from-white to-gray-50 rounded-3xl p-8 shadow-lg hover:shadow-2xl transition-all duration-700 border border-gray-200 hover:-translate-y-2 animate-fade-in-up`}
                style={{ 
                  animationDelay: `${benefit.delay}ms`,
                  transitionDelay: `${benefit.delay}ms`
                }}
              >
                <div className={`mb-6 transform group-hover:scale-110 group-hover:rotate-12 transition-all duration-500 ${benefit.color}`}>
                  <Icon name={benefit.icon} className="h-12 w-12" />
                </div>
                <h3 className="text-xl sm:text-2xl font-bold text-gray-900 mb-4 group-hover:text-transparent group-hover:bg-clip-text group-hover:bg-gradient-to-r group-hover:from-blue-600 group-hover:to-indigo-600 transition-all duration-300">{benefit.title}</h3>
                <p className="text-gray-600 text-sm sm:text-base leading-relaxed">{benefit.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works Section - Professional Redesign */}
      <section 
        ref={(el) => { sectionsRef.current['how-it-works'] = el; }}
        data-section-id="how-it-works"
        className={`relative py-24 sm:py-32 overflow-hidden transition-all duration-1000 ${isVisible['how-it-works'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}
      >
        {/* Background with gradient mesh */}
        <div className="absolute inset-0 bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
          <div className="absolute inset-0 bg-[linear-gradient(to_right,#8080800a_1px,transparent_1px),linear-gradient(to_bottom,#8080800a_1px,transparent_1px)] bg-[size:24px_24px]"></div>
          <div className="absolute top-0 left-1/4 w-96 h-96 bg-blue-400/10 rounded-full blur-3xl animate-float"></div>
          <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-purple-400/10 rounded-full blur-3xl animate-float-delayed"></div>
        </div>

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          {/* Header */}
          <div className={`text-center mb-20 transition-all duration-1000 delay-200 ${isVisible['how-it-works'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>
            <div className="inline-flex items-center gap-2 px-4 py-2 bg-blue-100 text-blue-700 rounded-full text-sm font-bold mb-6">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
              {t('landing.how_it_works_title')}
            </div>
            <h2 className="text-4xl sm:text-5xl md:text-6xl lg:text-7xl font-extrabold text-gray-900 mb-6 leading-tight">
              {t('landing.how_it_works_title')}
            </h2>
            <p className="text-xl sm:text-2xl text-gray-600 max-w-3xl mx-auto font-medium leading-relaxed">
              {t('landing.how_it_works_subtitle')}
            </p>
          </div>

          {/* Steps Container with Vertical Timeline for Mobile, Horizontal for Desktop */}
          <div className="relative">
            {/* Desktop: Horizontal Timeline with Curved Connections */}
            <div className="hidden lg:block relative">
              {/* Timeline Bar */}
              <div className="absolute top-24 left-0 right-0 h-1 bg-gradient-to-r from-blue-200 via-indigo-300 to-purple-200 rounded-full"></div>
              
              {/* Steps Grid */}
              <div className="grid grid-cols-4 gap-8 relative">
                {steps.map((step, index) => (
                  <div
                    key={index}
                    className={`relative group animate-fade-in-up`}
                    style={{ animationDelay: `${step.delay}ms` }}
                  >
                    {/* Timeline Dot */}
                    <div className="absolute top-20 left-1/2 transform -translate-x-1/2 -translate-y-1/2 z-10">
                      <div className="relative">
                        <div className="absolute inset-0 bg-blue-500 rounded-full animate-ping opacity-20"></div>
                        <div className="relative w-6 h-6 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-full border-4 border-white shadow-xl transform group-hover:scale-125 transition-all duration-300"></div>
                      </div>
                    </div>

                    {/* Step Card */}
                    <div className="relative bg-white rounded-3xl p-8 shadow-2xl hover:shadow-3xl transition-all duration-700 border border-gray-100 group-hover:-translate-y-4 group-hover:border-blue-300 overflow-hidden">
                      {/* Gradient Background on Hover */}
                      <div className="absolute inset-0 bg-gradient-to-br from-blue-50 to-indigo-50 opacity-0 group-hover:opacity-100 transition-opacity duration-500"></div>
                      
                      {/* Step Number Badge */}
                      <div className="absolute -top-3 -right-3 w-14 h-14 bg-gradient-to-br from-blue-600 via-indigo-600 to-purple-600 rounded-2xl flex items-center justify-center text-white font-extrabold text-lg shadow-xl transform group-hover:scale-110 group-hover:rotate-12 transition-all duration-500">
                        {step.number}
                      </div>

                      {/* Icon Container */}
                      <div className="relative mb-6">
                        <div className="w-20 h-20 mx-auto bg-gradient-to-br from-blue-100 to-indigo-100 rounded-2xl flex items-center justify-center transform group-hover:scale-110 group-hover:rotate-6 transition-all duration-500">
                          <Icon name={step.icon} className="h-9 w-9 text-blue-600 transform group-hover:scale-110 transition-transform duration-300" />
                        </div>
                      </div>

                      {/* Content */}
                      <h3 className="text-xl font-extrabold text-gray-900 mb-3 text-center group-hover:text-blue-600 transition-colors duration-300">
                        {step.title}
                      </h3>
                      <p className="text-gray-600 text-sm leading-relaxed text-center group-hover:text-gray-700 transition-colors duration-300">
                        {step.description}
                      </p>

                      {/* Bottom Accent Line */}
                      <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 transform scale-x-0 group-hover:scale-x-100 transition-transform duration-500"></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Mobile/Tablet: Vertical Timeline */}
            <div className="lg:hidden space-y-8">
              {steps.map((step, index) => (
                <div
                  key={index}
                  className={`relative group animate-fade-in-up`}
                  style={{ animationDelay: `${step.delay}ms` }}
                >
                  {/* Timeline Line */}
                  {index < steps.length - 1 && (
                    <div className="absolute left-8 top-24 bottom-0 w-0.5 bg-gradient-to-b from-blue-300 to-indigo-300"></div>
                  )}

                  {/* Timeline Dot */}
                  <div className="absolute left-6 top-0 transform -translate-x-1/2 z-10">
                    <div className="relative">
                      <div className="absolute inset-0 bg-blue-500 rounded-full animate-ping opacity-20"></div>
                      <div className="relative w-5 h-5 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-full border-3 border-white shadow-lg"></div>
                    </div>
                  </div>

                  {/* Step Card */}
                  <div className="ml-16 relative bg-white rounded-2xl p-6 shadow-xl hover:shadow-2xl transition-all duration-500 border border-gray-100 group-hover:border-blue-300 overflow-hidden">
                    {/* Gradient Background on Hover */}
                    <div className="absolute inset-0 bg-gradient-to-br from-blue-50 to-indigo-50 opacity-0 group-hover:opacity-100 transition-opacity duration-500"></div>

                    <div className="relative">
                      {/* Step Number */}
                      <div className="absolute -top-2 -left-2 w-12 h-12 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-xl flex items-center justify-center text-white font-extrabold text-sm shadow-lg">
                        {step.number}
                      </div>

                      {/* Content Row */}
                      <div className="flex items-start gap-4">
                        {/* Icon */}
                        <div className="flex-shrink-0 w-16 h-16 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-xl flex items-center justify-center transform group-hover:scale-110 transition-transform duration-300">
                          <Icon name={step.icon} className="h-8 w-8 text-blue-600" />
                        </div>

                        {/* Text Content */}
                        <div className="flex-1 pt-2">
                          <h3 className="text-lg font-extrabold text-gray-900 mb-2 group-hover:text-blue-600 transition-colors duration-300">
                            {step.title}
                          </h3>
                          <p className="text-gray-600 text-sm leading-relaxed group-hover:text-gray-700 transition-colors duration-300">
                            {step.description}
                          </p>
                        </div>
                      </div>

                      {/* Bottom Accent Line */}
                      <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-blue-600 to-indigo-600 transform scale-x-0 group-hover:scale-x-100 transition-transform duration-500"></div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Call to Action at Bottom */}
          <div className={`mt-20 text-center transition-all duration-1000 delay-500 ${isVisible['how-it-works'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>
            <Link
              href="/auth/register"
              className="inline-flex items-center gap-3 px-8 py-4 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-xl hover:from-blue-700 hover:to-indigo-700 transition-all shadow-xl hover:shadow-2xl font-bold text-lg transform hover:scale-105 duration-300"
            >
              <span>{t('landing.cta_primary')}</span>
              <Icon name="arrow-right" className="w-5 h-5" />
            </Link>
          </div>
        </div>
      </section>

      {/* Pricing Section */}
      <section 
        ref={(el) => { sectionsRef.current['pricing'] = el; }}
        data-section-id="pricing"
        className={`relative py-20 sm:py-28 transition-all duration-1000 ${isVisible['pricing'] ? 'opacity-100 scale-100' : 'opacity-0 scale-95'}`}
      >
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="relative bg-gradient-to-br from-blue-600 via-indigo-600 to-purple-600 rounded-3xl sm:rounded-[3rem] p-8 sm:p-12 md:p-16 text-white overflow-hidden shadow-2xl">
            {/* Background Pattern */}
            <div className="absolute inset-0 opacity-10">
              <div className="absolute inset-0" style={{
                backgroundImage: `radial-gradient(circle at 2px 2px, white 1px, transparent 0)`,
                backgroundSize: '40px 40px'
              }}></div>
            </div>
            
            <div className="relative z-10">
              <div className={`text-center mb-12 transition-all duration-1000 delay-200 ${isVisible['pricing'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>
                <h2 className="text-4xl sm:text-5xl md:text-6xl font-extrabold mb-4">
                  {t('landing.pricing_title')}
                </h2>
                <p className="text-xl sm:text-2xl opacity-90 max-w-3xl mx-auto mb-8 font-medium">
                  {t('landing.pricing_subtitle')}
                </p>
                <div className="inline-flex items-center gap-2 px-6 py-3 bg-yellow-400 text-yellow-900 rounded-full font-bold text-lg mb-8 shadow-xl animate-bounce">
                  <Icon name="gift" className="h-5 w-5" />
                  <span>{t('landing.pricing_badge')}</span>
                </div>
              </div>
              
              <div className={`max-w-md mx-auto bg-white rounded-3xl p-8 sm:p-10 shadow-2xl transform hover:scale-105 transition-all duration-500 animate-scale-in`}>
                <div className="text-center mb-8">
                  <h3 className="text-3xl font-extrabold text-gray-900 mb-4">{t('landing.pricing_plan_name')}</h3>
                  <div className="flex items-baseline justify-center gap-3 mb-2">
                    <span className="text-6xl sm:text-7xl font-extrabold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent animate-gradient">
                      {t('landing.pricing_price')}
                    </span>
                  </div>
                  <p className="text-gray-600 font-semibold">{t('landing.pricing_period')}</p>
                </div>
                
                <ul className="space-y-4 mb-8">
                  {[
                    t('landing.pricing_feature_1'),
                    t('landing.pricing_feature_2'),
                    t('landing.pricing_feature_3'),
                    t('landing.pricing_feature_4'),
                    t('landing.pricing_feature_5'),
                  ].map((feature, index) => (
                    <li key={index} className="flex items-start gap-3 animate-fade-in-left" style={{ animationDelay: `${index * 100}ms` }}>
                      <Icon name="success" className="w-6 h-6 text-green-500 flex-shrink-0 mt-0.5" />
                      <span className="text-gray-700 font-medium text-sm sm:text-base">{feature}</span>
                    </li>
                  ))}
                </ul>
                
                <Link
                  href="/auth/register"
                  className="block w-full text-center px-8 py-4 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-xl hover:from-blue-700 hover:to-indigo-700 transition-all shadow-xl hover:shadow-2xl font-bold text-lg transform hover:scale-105 duration-300"
                >
                  {t('landing.pricing_cta')}
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* FAQ Section */}
      <section 
        ref={(el) => { sectionsRef.current['faq'] = el; }}
        data-section-id="faq"
        className={`relative py-20 sm:py-28 bg-white/50 transition-all duration-1000 ${isVisible['faq'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}
      >
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className={`text-center mb-16 sm:mb-20 transition-all duration-1000 delay-200 ${isVisible['faq'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>
            <h2 className="text-4xl sm:text-5xl md:text-6xl font-extrabold text-gray-900 mb-6">
              {t('landing.faq_title')}
            </h2>
            <p className="text-xl sm:text-2xl text-gray-600 font-medium">
              {t('landing.faq_subtitle')}
            </p>
          </div>
          
          <div className="space-y-4 sm:space-y-6">
            {faqs.map((faq, index) => (
              <div
                key={index}
                className={`group bg-white p-6 sm:p-8 rounded-2xl shadow-lg hover:shadow-xl border-2 border-gray-100 hover:border-blue-200 transition-all duration-500 animate-fade-in-up`}
                style={{ animationDelay: `${faq.delay}ms` }}
              >
                <h3 className="text-lg sm:text-xl font-bold text-gray-900 mb-3 group-hover:text-blue-600 transition-colors duration-300">
                  {faq.question}
                </h3>
                <p className="text-gray-600 text-sm sm:text-base leading-relaxed">{faq.answer}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Final CTA Section */}
      <section 
        ref={(el) => { sectionsRef.current['cta'] = el; }}
        data-section-id="cta"
        className={`relative py-20 sm:py-28 transition-all duration-1000 ${isVisible['cta'] ? 'opacity-100 scale-100' : 'opacity-0 scale-95'}`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="relative bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 rounded-3xl sm:rounded-[3rem] p-12 sm:p-16 md:p-20 text-center text-white overflow-hidden shadow-2xl">
            {/* Animated Background */}
            <div className="absolute inset-0 opacity-20">
              <div className="absolute top-0 left-0 w-72 h-72 bg-white rounded-full blur-3xl animate-pulse"></div>
              <div className="absolute bottom-0 right-0 w-72 h-72 bg-white rounded-full blur-3xl animate-pulse" style={{ animationDelay: '1s' }}></div>
            </div>
            
            <div className="relative z-10">
              <h2 className={`text-4xl sm:text-5xl md:text-6xl font-extrabold mb-6 transition-all duration-1000 delay-200 ${isVisible['cta'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>
                {t('landing.cta_section_title')}
              </h2>
              <p className={`text-xl sm:text-2xl mb-10 opacity-90 max-w-3xl mx-auto font-medium transition-all duration-1000 delay-300 ${isVisible['cta'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>
                {t('landing.cta_section_subtitle')}
              </p>
              
              <div className={`flex flex-col sm:flex-row gap-4 justify-center items-center mb-8 transition-all duration-1000 delay-400 ${isVisible['cta'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>
                <Link
                  href="/auth/register"
                  className="group relative px-12 py-6 bg-white text-blue-600 rounded-2xl hover:bg-gray-50 transition-all shadow-2xl font-bold text-lg sm:text-xl transform hover:scale-110 duration-300 overflow-hidden"
                >
                  <span className="absolute inset-0 bg-gradient-to-r from-blue-600/0 via-blue-600/10 to-blue-600/0 translate-x-[-200%] group-hover:translate-x-[200%] transition-transform duration-1000"></span>
                  <span className="relative flex items-center gap-3">
                    {t('landing.cta_final')}
                    <Icon name="arrow-right" className="w-6 h-6 group-hover:translate-x-2 transition-transform" />
                  </span>
                </Link>
                <Link
                  href="/auth/login"
                  className="px-12 py-6 bg-white/20 backdrop-blur-sm text-white rounded-2xl hover:bg-white/30 transition-all border-2 border-white/50 font-bold text-lg sm:text-xl transform hover:scale-105 duration-300"
                >
                  {t('landing.cta_secondary')}
                </Link>
              </div>
              
              <div className={`flex flex-wrap items-center justify-center gap-6 text-sm sm:text-base opacity-90 transition-all duration-1000 delay-500 ${isVisible['cta'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>
                {t('landing.cta_note').split('•').map((note, index) => (
                  <div key={index} className="flex items-center gap-2">
                    <Icon name="success" className="w-5 h-5" />
                    <span className="font-semibold">{note.replace('✓', '').trim()}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative bg-gray-900 text-gray-300 py-16 sm:py-20 animate-fade-in">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8 sm:gap-12 mb-12">
            <div className="animate-fade-in-up" style={{ animationDelay: '0ms' }}>
              <div className="flex items-center space-x-3 rtl:space-x-reverse mb-6">
                <div className="w-12 h-12 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-xl flex items-center justify-center shadow-lg">
                  <svg className="w-7 h-7 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <span className="text-2xl font-extrabold text-white">{t('landing.app_name')}</span>
              </div>
              <p className="text-gray-400 text-sm sm:text-base leading-relaxed">{t('landing.footer_description')}</p>
            </div>
            
            <div className="animate-fade-in-up" style={{ animationDelay: '100ms' }}>
              <h3 className="text-white font-bold text-lg mb-6">{t('landing.footer_links_title')}</h3>
              <ul className="space-y-3">
                <li>
                  <Link href="/auth/login" className="text-gray-400 hover:text-white transition-colors text-sm sm:text-base">
                    {t('landing.login')}
                  </Link>
                </li>
                <li>
                  <Link href="/auth/register" className="text-gray-400 hover:text-white transition-colors text-sm sm:text-base">
                    {t('landing.get_started')}
                  </Link>
                </li>
                <li>
                  <Link href="/support" className="text-gray-400 hover:text-white transition-colors text-sm sm:text-base">
                    {t('landing.support_project')}
                  </Link>
                </li>
              </ul>
            </div>
            
            <div className="animate-fade-in-up" style={{ animationDelay: '200ms' }}>
              <h3 className="text-white font-bold text-lg mb-6">{t('landing.footer_features_title')}</h3>
              <ul className="space-y-3 text-sm sm:text-base text-gray-400">
                <li>{t('landing.footer_feature_1')}</li>
                <li>{t('landing.footer_feature_2')}</li>
                <li>{t('landing.footer_feature_3')}</li>
              </ul>
            </div>
            
            <div className="animate-fade-in-up" style={{ animationDelay: '300ms' }}>
              <h3 className="text-white font-bold text-lg mb-6">{t('landing.footer_support_title')}</h3>
              <p className="text-gray-400 text-sm sm:text-base mb-3 leading-relaxed">{t('landing.footer_support_text')}</p>
              <p className="text-blue-400 font-semibold text-sm sm:text-base">{t('landing.footer_contact')}</p>
            </div>
          </div>
          
          <div className="border-t border-gray-800 pt-8 text-center">
            <p className="text-gray-400 text-sm sm:text-base">
              &copy; {new Date().getFullYear()} {t('landing.app_name')}. {t('landing.footer_rights')}
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
