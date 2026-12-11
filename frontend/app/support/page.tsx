'use client';

import Link from 'next/link';
import { useLanguage } from '@/contexts/LanguageContext';
import { Icon } from '@/components/Icon';
import { useEffect, useRef, useState } from 'react';

export default function SupportPage() {
  const { t, dir } = useLanguage();
  const [isVisible, setIsVisible] = useState<Record<string, boolean>>({});
  const sectionsRef = useRef<Record<string, HTMLElement | null>>({});
  const [donationAmount, setDonationAmount] = useState<string>('');
  const [donationCurrency, setDonationCurrency] = useState<string>('USD');
  const [donationNote, setDonationNote] = useState<string>('');
  const [showThankYou, setShowThankYou] = useState(false);

  // Mock statistics - يمكن ربطها بـ API لاحقاً
  const stats = {
    totalDonations: 1250,
    totalSupporters: 45,
    thisMonth: 320,
    goal: 5000,
  };

  const progress = (stats.totalDonations / stats.goal) * 100;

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

  const waysToSupport = [
    {
      icon: 'debts',
      title: t('support.way_direct_title'),
      description: t('support.way_direct_desc'),
      details: t('support.way_direct_details'),
      gradient: 'from-blue-500 to-cyan-500',
      delay: 0,
    },
    {
      icon: 'laptop',
      title: t('support.way_github_title'),
      description: t('support.way_github_desc'),
      details: t('support.way_github_details'),
      gradient: 'from-purple-500 to-pink-500',
      delay: 100,
    },
    {
      icon: 'megaphone',
      title: t('support.way_share_title'),
      description: t('support.way_share_desc'),
      details: t('support.way_share_details'),
      gradient: 'from-green-500 to-emerald-500',
      delay: 200,
    },
    {
      icon: 'chat',
      title: t('support.way_feedback_title'),
      description: t('support.way_feedback_desc'),
      details: t('support.way_feedback_details'),
      gradient: 'from-orange-500 to-red-500',
      delay: 300,
    },
  ];

  const whySupport = [
    {
      icon: 'sparkles',
      title: t('support.why_1_title'),
      description: t('support.why_1_desc'),
      gradient: 'from-blue-500 to-indigo-500',
      delay: 0,
    },
    {
      icon: 'monitor',
      title: t('support.why_2_title'),
      description: t('support.why_2_desc'),
      gradient: 'from-purple-500 to-pink-500',
      delay: 100,
    },
    {
      icon: 'maintenance',
      title: t('support.why_3_title'),
      description: t('support.why_3_desc'),
      gradient: 'from-green-500 to-emerald-500',
      delay: 200,
    },
    {
      icon: 'infinity',
      title: t('support.why_4_title'),
      description: t('support.why_4_desc'),
      gradient: 'from-orange-500 to-red-500',
      delay: 300,
    },
  ];

  const handleDonation = (e: React.FormEvent) => {
    e.preventDefault();
    // هنا يمكن إضافة منطق إرسال التبرع
    setShowThankYou(true);
    setTimeout(() => {
      setShowThankYou(false);
      setDonationAmount('');
      setDonationNote('');
    }, 5000);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 bg-white/80 backdrop-blur-xl border-b border-gray-200/50 shadow-sm transition-all duration-300">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-20">
            <Link href="/" className="flex items-center space-x-3 rtl:space-x-reverse">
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
                <p className="text-xs text-gray-500 font-medium hidden sm:block">{t('support.title')}</p>
              </div>
            </Link>
            <div className="flex items-center space-x-3 rtl:space-x-reverse">
              <Link
                href="/"
                className="px-5 py-2.5 text-gray-700 hover:text-gray-900 font-semibold transition-all duration-200 hover:bg-gray-100 rounded-lg"
              >
                {t('landing.cta_secondary')}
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

      {/* Hero Section */}
      <section className="relative pt-32 pb-20 sm:pt-40 sm:pb-28 overflow-hidden">
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute -top-40 -right-40 w-80 h-80 bg-gradient-to-br from-blue-400/20 to-indigo-400/20 rounded-full blur-3xl animate-float"></div>
          <div className="absolute top-60 -left-40 w-80 h-80 bg-gradient-to-br from-purple-400/20 to-pink-400/20 rounded-full blur-3xl animate-float-delayed"></div>
        </div>
        
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center animate-fade-in-up">
            <div className="inline-flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-green-100 to-emerald-100 text-green-800 rounded-full text-sm font-bold mb-8 shadow-lg border border-green-200/50 animate-scale-in">
              {t('landing.open_source_badge')}
            </div>
            
            <h1 className="text-5xl sm:text-6xl md:text-7xl lg:text-8xl font-extrabold text-gray-900 mb-6 leading-tight tracking-tight animate-fade-in-up-delayed">
              <span className="block">{t('support.hero_title')}</span>
            </h1>
            
            <p className="text-lg sm:text-xl md:text-2xl text-gray-600 mb-4 max-w-4xl mx-auto leading-relaxed font-medium animate-fade-in-up-delayed-2">
              {t('support.hero_subtitle')}
            </p>
            
            <p className="text-base sm:text-lg text-gray-500 mb-10 max-w-3xl mx-auto leading-relaxed animate-fade-in-up-delayed-2">
              {t('support.hero_desc')}
            </p>
          </div>
        </div>
      </section>

      {/* Statistics Section */}
      <section 
        ref={(el) => { sectionsRef.current['stats'] = el; }}
        data-section-id="stats"
        className={`relative py-16 sm:py-20 transition-all duration-1000 ${isVisible['stats'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl sm:text-4xl md:text-5xl font-extrabold text-gray-900 mb-4">
              {t('support.stats_title')}
            </h2>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-12">
            <div className="bg-white rounded-2xl p-6 shadow-lg border border-gray-100">
              <div className="mb-3"><Icon name="money" className="mx-auto h-8 w-8 text-gray-700" /></div>
              <div className="text-3xl font-extrabold text-gray-900 mb-2">
                ${stats.totalDonations.toLocaleString()}
              </div>
              <div className="text-gray-600 text-sm font-semibold">{t('support.total_donations')}</div>
            </div>
            
            <div className="bg-white rounded-2xl p-6 shadow-lg border border-gray-100">
              <div className="mb-3"><Icon name="users" className="mx-auto h-8 w-8 text-gray-700" /></div>
              <div className="text-3xl font-extrabold text-gray-900 mb-2">
                {stats.totalSupporters}
              </div>
              <div className="text-gray-600 text-sm font-semibold">{t('support.total_supporters')}</div>
            </div>
            
            <div className="bg-white rounded-2xl p-6 shadow-lg border border-gray-100">
              <div className="mb-3"><Icon name="calendar" className="mx-auto h-8 w-8 text-gray-700" /></div>
              <div className="text-3xl font-extrabold text-gray-900 mb-2">
                ${stats.thisMonth}
              </div>
              <div className="text-gray-600 text-sm font-semibold">{t('support.this_month')}</div>
            </div>
            
            <div className="bg-white rounded-2xl p-6 shadow-lg border border-gray-100">
              <div className="mb-3"><Icon name="goals" className="mx-auto h-8 w-8 text-gray-700" /></div>
              <div className="text-3xl font-extrabold text-gray-900 mb-2">
                ${stats.goal.toLocaleString()}
              </div>
              <div className="text-gray-600 text-sm font-semibold">{t('support.goal')}</div>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="bg-white rounded-2xl p-6 shadow-lg border border-gray-100">
            <div className="flex justify-between items-center mb-3">
              <span className="text-gray-700 font-semibold">{t('support.progress')}</span>
              <span className="text-gray-700 font-bold">{Math.round(progress)}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-4 overflow-hidden">
              <div 
                className="bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 h-4 rounded-full transition-all duration-1000"
                style={{ width: `${Math.min(progress, 100)}%` }}
              ></div>
            </div>
          </div>
        </div>
      </section>

      {/* Ways to Support Section */}
      <section 
        ref={(el) => { sectionsRef.current['ways'] = el; }}
        data-section-id="ways"
        className={`relative py-20 sm:py-28 bg-white/50 transition-all duration-1000 ${isVisible['ways'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-4xl sm:text-5xl md:text-6xl font-extrabold text-gray-900 mb-6">
              {t('support.ways_title')}
            </h2>
            <p className="text-xl sm:text-2xl text-gray-600 max-w-3xl mx-auto font-medium">
              {t('support.ways_subtitle')}
            </p>
          </div>
          
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 sm:gap-8">
            {waysToSupport.map((way, index) => (
              <div
                key={index}
                className="group relative bg-white rounded-3xl p-6 sm:p-8 shadow-xl hover:shadow-2xl transition-all duration-700 border border-gray-100 hover:-translate-y-3 overflow-hidden animate-fade-in-up"
                style={{ animationDelay: `${way.delay}ms` }}
              >
                <div className={`absolute inset-0 bg-gradient-to-br ${way.gradient} opacity-0 group-hover:opacity-5 transition-opacity duration-500`}></div>
                
                <div className="relative mb-6">
                  <div className={`inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-br ${way.gradient} shadow-lg group-hover:scale-110 group-hover:rotate-6 transition-all duration-500`}>
                    <Icon name={way.icon} className="h-8 w-8 text-white transform group-hover:scale-110 transition-transform duration-300" />
                  </div>
                </div>
                
                <h3 className="text-xl sm:text-2xl font-bold text-gray-900 mb-3 group-hover:text-transparent group-hover:bg-clip-text group-hover:bg-gradient-to-r group-hover:from-blue-600 group-hover:to-indigo-600 transition-all duration-300">
                  {way.title}
                </h3>
                <p className="text-gray-600 mb-4 text-sm sm:text-base leading-relaxed font-medium">
                  {way.description}
                </p>
                <p className="text-gray-500 text-xs sm:text-sm leading-relaxed">
                  {way.details}
                </p>
                
                <div className={`absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r ${way.gradient} transform scale-x-0 group-hover:scale-x-100 transition-transform duration-500`}></div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Why Support Section */}
      <section 
        ref={(el) => { sectionsRef.current['why'] = el; }}
        data-section-id="why"
        className={`relative py-20 sm:py-28 transition-all duration-1000 ${isVisible['why'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-4xl sm:text-5xl md:text-6xl font-extrabold text-gray-900 mb-6">
              {t('support.why_title')}
            </h2>
            <p className="text-xl sm:text-2xl text-gray-600 max-w-3xl mx-auto font-medium">
              {t('support.why_subtitle')}
            </p>
          </div>
          
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 sm:gap-8">
            {whySupport.map((item, index) => (
              <div
                key={index}
                className="relative group bg-gradient-to-br from-white to-gray-50 rounded-3xl p-8 shadow-lg hover:shadow-2xl transition-all duration-700 border border-gray-200 hover:-translate-y-2 animate-fade-in-up"
                style={{ animationDelay: `${item.delay}ms` }}
              >
                <div className={`mb-6 transform group-hover:scale-110 group-hover:rotate-12 transition-all duration-500`}>
                  <Icon name={item.icon} className="h-12 w-12 text-gray-700" />
                </div>
                <h3 className="text-xl sm:text-2xl font-bold text-gray-900 mb-4 group-hover:text-transparent group-hover:bg-clip-text group-hover:bg-gradient-to-r group-hover:from-blue-600 group-hover:to-indigo-600 transition-all duration-300">
                  {item.title}
                </h3>
                <p className="text-gray-600 text-sm sm:text-base leading-relaxed">
                  {item.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Donation Form Section */}
      <section 
        ref={(el) => { sectionsRef.current['donation'] = el; }}
        data-section-id="donation"
        className={`relative py-20 sm:py-28 bg-white/50 transition-all duration-1000 ${isVisible['donation'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}
      >
        <div className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-4xl sm:text-5xl md:text-6xl font-extrabold text-gray-900 mb-6">
              {t('support.donation_title')}
            </h2>
            <p className="text-xl sm:text-2xl text-gray-600 font-medium">
              {t('support.donation_subtitle')}
            </p>
          </div>
          
          <div className="bg-white rounded-3xl p-8 sm:p-10 shadow-2xl border border-gray-100">
            {showThankYou ? (
              <div className="text-center py-8">
                <Icon name="gift" className="mx-auto h-14 w-14" />
                <h3 className="text-2xl font-extrabold text-gray-900 mb-3">
                  {t('support.thank_you')}
                </h3>
                <p className="text-gray-600">
                  {t('support.thank_you_desc')}
                </p>
              </div>
            ) : (
              <form onSubmit={handleDonation} className="space-y-6">
                <div>
                  <label className="block text-sm font-semibold text-gray-700 mb-2">
                    {t('support.donation_amount')}
                  </label>
                  <input
                    type="number"
                    value={donationAmount}
                    onChange={(e) => setDonationAmount(e.target.value)}
                    className="w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="0.00"
                    min="1"
                    step="0.01"
                    required
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-semibold text-gray-700 mb-2">
                    {t('support.donation_currency')}
                  </label>
                  <select
                    value={donationCurrency}
                    onChange={(e) => setDonationCurrency(e.target.value)}
                    className="w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  >
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                    <option value="SAR">SAR</option>
                    <option value="AED">AED</option>
                    <option value="EGP">EGP</option>
                    <option value="IQD">IQD</option>
                  </select>
                </div>
                
                <div>
                  <label className="block text-sm font-semibold text-gray-700 mb-2">
                    {t('support.donation_note')}
                  </label>
                  <textarea
                    value={donationNote}
                    onChange={(e) => setDonationNote(e.target.value)}
                    className="w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    rows={3}
                    placeholder={t('support.donation_note')}
                  />
                </div>
                
                <button
                  type="submit"
                  className="w-full px-8 py-4 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-xl hover:from-blue-700 hover:to-indigo-700 transition-all shadow-xl hover:shadow-2xl font-bold text-lg transform hover:scale-105 duration-300"
                >
                  {t('support.donation_button')}
                </button>
              </form>
            )}
          </div>
        </div>
      </section>

      {/* Transparency Section */}
      <section 
        ref={(el) => { sectionsRef.current['transparency'] = el; }}
        data-section-id="transparency"
        className={`relative py-20 sm:py-28 transition-all duration-1000 ${isVisible['transparency'] ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}
      >
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-4xl sm:text-5xl md:text-6xl font-extrabold text-gray-900 mb-6">
              {t('support.transparency_title')}
            </h2>
            <p className="text-xl sm:text-2xl text-gray-600 font-medium mb-8">
              {t('support.transparency_subtitle')}
            </p>
          </div>
          
          <div className="bg-white rounded-3xl p-8 sm:p-10 shadow-2xl border border-gray-100">
            <p className="text-gray-700 text-lg leading-relaxed text-center">
              {t('support.transparency_desc')}
            </p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative bg-gray-900 text-gray-300 py-16 sm:py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8 sm:gap-12 mb-12">
            <div>
              <div className="flex items-center space-x-3 rtl:space-x-reverse mb-6">
                <div className="w-12 h-12 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-xl flex items-center justify-center shadow-lg">
                  <svg className="w-7 h-7 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <span className="text-2xl font-extrabold text-white">{t('landing.app_name')}</span>
              </div>
              <p className="text-gray-400 text-sm sm:text-base leading-relaxed">
                {t('landing.footer_description')}
              </p>
            </div>
            
            <div>
              <h3 className="text-white font-bold text-lg mb-6">{t('landing.footer_links_title')}</h3>
              <ul className="space-y-3">
                <li>
                  <Link href="/" className="text-gray-400 hover:text-white transition-colors text-sm sm:text-base">
                    {t('landing.cta_secondary')}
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
            
            <div>
              <h3 className="text-white font-bold text-lg mb-6">{t('landing.footer_features_title')}</h3>
              <ul className="space-y-3 text-sm sm:text-base text-gray-400">
                <li>{t('landing.footer_feature_1')}</li>
                <li>{t('landing.footer_feature_2')}</li>
                <li>{t('landing.footer_feature_3')}</li>
              </ul>
            </div>
            
            <div>
              <h3 className="text-white font-bold text-lg mb-6">{t('landing.footer_support_title')}</h3>
              <p className="text-gray-400 text-sm sm:text-base mb-3 leading-relaxed">
                {t('landing.footer_support_text')}
              </p>
              <p className="text-blue-400 font-semibold text-sm sm:text-base">
                {t('landing.footer_contact')}
              </p>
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

