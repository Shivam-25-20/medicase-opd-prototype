import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  HeartPulse,
  LayoutDashboard,
  BarChart3,
  Network,
  ShieldCheck,
  LogIn,
  LogOut,
  ClipboardCheck,
  User,
  MonitorCheck,
  Tv,
  Menu,
  X,
} from 'lucide-react';
import { useLanguage } from '../../hooks/useLanguage';
import { useAuth, getRoleHomePath } from '../../hooks/useAuth';
import { LanguageSelector } from './LanguageSelector';

export const Navbar: React.FC = () => {
  const { t } = useLanguage();
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname]);

  const isActive = (path: string) => {
    if (path === '/' && location.pathname === '/') return true;
    if (path !== '/' && location.pathname.startsWith(path)) return true;
    return false;
  };

  const navLinks: Array<{ name: string; path: string; icon: any }> = [
    { name: t.nav.home, path: '/', icon: HeartPulse },
  ];

  if (!user) {
    navLinks.push({ name: 'Digital Kiosk', path: '/kiosk', icon: MonitorCheck });
  } else if (user.role === 'patient') {
    navLinks.push({ name: 'My Portal', path: '/patient', icon: User });
  } else if (user.role === 'reception') {
    navLinks.push({ name: 'Reception Desk', path: '/reception', icon: ClipboardCheck });
  } else if (user.role === 'doctor') {
    navLinks.push({ name: t.nav.doctorDashboard, path: '/doctor', icon: LayoutDashboard });
    navLinks.push({ name: t.nav.analytics, path: '/analytics', icon: BarChart3 });
  } else if (user.role === 'superadmin') {
    navLinks.push({ name: 'SuperAdmin', path: '/admin', icon: ShieldCheck });
    navLinks.push({ name: 'Reception', path: '/reception', icon: ClipboardCheck });
    navLinks.push({ name: t.nav.doctorDashboard, path: '/doctor', icon: LayoutDashboard });
    navLinks.push({ name: t.nav.analytics, path: '/analytics', icon: BarChart3 });
  }

  navLinks.push({ name: 'Token Board', path: '/queue-display', icon: Tv });
  navLinks.push({ name: t.nav.integrations, path: '/settings/integrations', icon: Network });

  const handleSignOut = () => {
    logout();
    navigate('/login');
  };

  return (
    <nav className="no-print bg-white border-b border-slate-200 sticky top-0 z-40 shadow-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16 items-center">
          <div className="flex items-center gap-6">
            <Link to="/" className="flex items-center gap-2.5 group">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-700 to-brand-500 flex items-center justify-center text-white shadow-xs group-hover:scale-105 transition-transform">
                <HeartPulse className="w-6 h-6" />
              </div>
              <div>
                <span className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-1.5">
                  MediCare
                  <span className="text-2xs font-semibold uppercase bg-brand-100 text-brand-800 px-1.5 py-0.5 rounded border border-brand-200">
                    OPD / AI
                  </span>
                </span>
                <p className="text-2xs text-slate-500 font-medium hidden sm:block">
                  OPD Booking, Kiosk Intake &amp; Digital Rx
                </p>
              </div>
            </Link>

            <div className="hidden md:flex items-center space-x-1 pl-4 border-l border-slate-200">
              {navLinks.map((link) => {
                const Icon = link.icon;
                const active = isActive(link.path);
                return (
                  <Link
                    key={link.path}
                    to={link.path}
                    className={`flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                      active
                        ? 'bg-brand-50 text-brand-800 font-semibold'
                        : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100/70'
                    }`}
                  >
                    <Icon className={`w-4 h-4 ${active ? 'text-brand-700' : 'text-slate-400'}`} />
                    {link.name}
                  </Link>
                );
              })}
            </div>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <LanguageSelector />

            {user ? (
              <div className="hidden sm:flex items-center gap-2">
                <Link
                  to={getRoleHomePath(user.role)}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-100 text-slate-800 text-xs font-bold"
                >
                  <span className="uppercase text-3xs px-1.5 py-0.5 rounded bg-brand-700 text-white">
                    {user.role}
                  </span>
                  <span className="max-w-[120px] truncate">{user.full_name}</span>
                </Link>
                <button
                  type="button"
                  onClick={handleSignOut}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 transition-colors"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  <span>Sign Out</span>
                </button>
              </div>
            ) : (
              <Link
                to="/login"
                className="hidden sm:inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs sm:text-sm font-semibold text-white bg-brand-700 hover:bg-brand-800 shadow-xs transition-all"
              >
                <LogIn className="w-4 h-4" />
                <span>Sign In</span>
              </Link>
            )}

            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={mobileMenuOpen}
              className="md:hidden p-2 rounded-lg text-slate-600 hover:text-slate-900 hover:bg-slate-100 border border-slate-200"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {/* Mobile / Tablet Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="md:hidden border-t border-slate-200 py-3 space-y-2">
            <div className="grid grid-cols-1 gap-1">
              {navLinks.map((link) => {
                const Icon = link.icon;
                const active = isActive(link.path);
                return (
                  <Link
                    key={`mob-${link.path}`}
                    to={link.path}
                    className={`flex items-center gap-2 px-3 py-2.5 rounded-xl text-sm font-semibold transition-colors ${
                      active
                        ? 'bg-brand-50 text-brand-800'
                        : 'text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    <Icon className={`w-4 h-4 ${active ? 'text-brand-700' : 'text-slate-400'}`} />
                    <span>{link.name}</span>
                  </Link>
                );
              })}
            </div>
            <div className="pt-2 border-t border-slate-100 flex items-center justify-between gap-2">
              {user ? (
                <>
                  <Link
                    to={getRoleHomePath(user.role)}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-100 text-slate-800 text-xs font-bold"
                  >
                    <span className="uppercase text-3xs px-1.5 py-0.5 rounded bg-brand-700 text-white">
                      {user.role}
                    </span>
                    <span className="truncate max-w-[160px]">{user.full_name}</span>
                  </Link>
                  <button
                    type="button"
                    onClick={handleSignOut}
                    className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-bold text-slate-700 bg-slate-100 hover:bg-slate-200"
                  >
                    <LogOut className="w-3.5 h-3.5" />
                    <span>Sign Out</span>
                  </button>
                </>
              ) : (
                <Link
                  to="/login"
                  className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl text-xs font-bold text-white bg-brand-700 hover:bg-brand-800"
                >
                  <LogIn className="w-4 h-4" />
                  <span>Sign In</span>
                </Link>
              )}
            </div>
          </div>
        )}
      </div>
    </nav>
  );
};
