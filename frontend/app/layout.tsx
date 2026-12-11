'use client';

import AppProviders from '@/components/AppProviders';
import AppShell from '@/components/AppShell';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import './globals.css';

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        {/* Apply the saved theme before first paint to avoid a flash of the
            wrong theme (FOUC). Mirrors the logic in ThemeContext. */}
        <script
          dangerouslySetInnerHTML={{
            __html:
              "(function(){try{var t=localStorage.getItem('theme')||'system';var d=t==='dark'||(t==='system'&&window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches);var r=document.documentElement;r.classList.toggle('dark',d);r.setAttribute('data-theme',d?'dark':'light');}catch(e){}})();",
          }}
        />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=Cairo:wght@300;400;500;600;700;800;900&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="bg-gray-50 min-h-screen">
        <AppProviders>
          <LayoutWrapper>{children}</LayoutWrapper>
        </AppProviders>
      </body>
    </html>
  );
}

function LayoutWrapper({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mounted, setMounted] = useState(false);
  
  useEffect(() => {
    setMounted(true);
  }, []);
  
  // Wait for mount to avoid hydration issues
  if (!mounted) {
    return <>{children}</>;
  }
  
  const isLandingPage = pathname === '/';
  const isAuthPage = pathname?.startsWith('/auth/');
  const isSupportPage = pathname === '/support';
  
  // Don't use AppShell for landing page, auth pages, or support page
  if (isLandingPage || isAuthPage || isSupportPage) {
    return <>{children}</>;
  }
  
  return <AppShell>{children}</AppShell>;
}
