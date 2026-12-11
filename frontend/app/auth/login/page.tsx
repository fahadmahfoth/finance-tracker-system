'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { authAPI } from '@/lib/api';
import { useLanguage } from '@/contexts/LanguageContext';
import LanguageToggle from '@/components/LanguageToggle';
import { Icon } from '@/components/Icon';
import GoogleLogo from '@/components/GoogleLogo';
import { signInWithGoogle, isFirebaseInitialized } from '@/lib/firebase';

export default function LoginPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [oauthLoading, setOauthLoading] = useState<string | null>(null);
  const [isFirebaseReady, setIsFirebaseReady] = useState(false);

  // Check Firebase initialization status
  useEffect(() => {
    setIsFirebaseReady(isFirebaseInitialized());
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await authAPI.login(username, password);
      router.push('/system/dashboard');
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || t('messages.error.login_failed'));
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSignIn = async () => {
    setError('');
    setOauthLoading('google');
    try {
      const user = await signInWithGoogle();
      const idToken = await user.getIdToken();
      console.log('Firebase ID Token obtained, sending to backend...');
      const response = await authAPI.firebaseAuth(idToken, 'google');
      console.log('Backend response:', response);
      router.push('/system/dashboard');
    } catch (error: any) {
      console.error('Google sign in error:', error);
      console.error('Error details:', {
        message: error.message,
        response: error.response?.data,
        status: error.response?.status
      });
      
      // Show user-friendly error message
      if (error.message && error.message.includes('Firebase is not initialized')) {
        setError(t('auth.firebase_not_configured') || 'Firebase is not configured. Please check FIREBASE_SETUP.md for instructions.');
      } else if (error.response?.data?.error) {
        // Show backend error message
        setError(error.response.data.error);
      } else {
        setError(error.message || t('auth.oauth_error'));
      }
    } finally {
      setOauthLoading(null);
    }
  };


  return (
    <div className="flex items-center justify-center min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 px-4">
      <div className="w-full max-w-md">
        {/* Language Toggle */}
        <div className="flex justify-end mb-4">
          <LanguageToggle />
        </div>

        {/* Logo/Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-2xl shadow-lg mb-4">
            <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h1 className="text-4xl font-bold text-gray-900 mb-2">{t('auth.welcome_back')}</h1>
          <p className="text-gray-600">{t('auth.sign_in')}</p>
        </div>

        {/* Login Form */}
        <div className="bg-white rounded-2xl shadow-2xl p-8 border border-gray-200">
          <form onSubmit={handleSubmit} className="space-y-6">
            {error && (
              <div className="bg-red-50 border-2 border-red-200 text-red-800 px-4 py-3 rounded-xl flex items-center gap-2">
                <Icon name="danger" className="w-5 h-5 flex-shrink-0" />
                <span className="text-sm font-medium">{error}</span>
              </div>
            )}

            <div>
              <label className="block mb-2 text-sm font-semibold text-gray-700">
                {t('auth.username')} <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                placeholder={t('auth.username')}
                required
              />
            </div>

            <div>
              <label className="block mb-2 text-sm font-semibold text-gray-700">
                {t('auth.password')} <span className="text-red-500">*</span>
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full border-2 border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all bg-white text-gray-900"
                placeholder={t('auth.password')}
                required
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-semibold px-6 py-3 rounded-xl hover:from-blue-700 hover:to-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 disabled:transform-none"
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <Icon name="refresh" className="h-5 w-5 animate-spin" />
                  {t('auth.logging_in')}
                </span>
              ) : (
                t('auth.sign_in')
              )}
            </button>

            <div className="text-center pt-4 border-t border-gray-200">
              <p className="text-sm text-gray-600">
                {t('auth.dont_have_account')}{' '}
                <Link href="/auth/register" className="text-blue-600 hover:text-blue-700 font-semibold hover:underline transition-colors">
                  {t('auth.create_account')}
                </Link>
              </p>
            </div>
          </form>

          {/* OAuth Buttons */}
          <div className="mt-6 pt-6 border-t border-gray-200">
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-gray-300"></div>
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="px-2 bg-white text-gray-500">{t('auth.or_continue_with')}</span>
              </div>
            </div>

            <div className="mt-6">
              {!isFirebaseReady && (
                <div className="mb-4 p-4 bg-yellow-50 border-2 border-yellow-200 rounded-xl">
                  <div className="flex items-start gap-3">
                    <Icon name="warning" className="w-5 h-5 text-yellow-600 flex-shrink-0 mt-0.5" />
                    <div className="flex-1">
                      <p className="text-sm font-semibold text-yellow-800 mb-1">
                        {t('auth.firebase_not_configured')}
                      </p>
                      <p className="text-xs text-yellow-700">
                        {t('auth.firebase_setup_required') || 'Please configure Firebase to use Google Sign In. See FIREBASE_SETUP.md for instructions.'}
                      </p>
                    </div>
                  </div>
                </div>
              )}
              
              {/* Google Sign In */}
              <button
                onClick={handleGoogleSignIn}
                disabled={oauthLoading !== null || !isFirebaseReady}
                className="w-full flex items-center justify-center gap-3 bg-white border-2 border-gray-300 rounded-xl px-4 py-3 hover:bg-gray-50 hover:border-gray-400 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 font-medium text-gray-700 shadow-sm hover:shadow-md"
              >
                {oauthLoading === 'google' ? (
                  <Icon name="refresh" className="h-5 w-5 animate-spin" />
                ) : (
                  <GoogleLogo className="w-5 h-5" />
                )}
                <span>{t('auth.sign_in_with_google')}</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
