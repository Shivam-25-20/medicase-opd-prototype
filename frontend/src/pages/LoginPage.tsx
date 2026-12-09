import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Lock,
  Mail,
  AlertCircle,
  LogIn,
  ShieldAlert,
  UserPlus,
  Stethoscope,
  User,
  ClipboardCheck,
  ShieldCheck,
  Eye,
  EyeOff,
  MonitorCheck,
  CalendarClock,
  FileText,
  ArrowRight,
  HeartPulse,
} from 'lucide-react';
import { useAuth, getRoleHomePath } from '../hooks/useAuth';
import { useLanguage } from '../hooks/useLanguage';

const ROLE_CARDS = [
  {
    id: 'patient',
    label: 'Patient Portal',
    hiLabel: 'मरीज़ पोर्टल',
    email: 'patient1@medicare.demo',
    desc: 'Book 15-min slots, start intake online or at kiosk & view Rx',
    icon: User,
  },
  {
    id: 'doctor',
    label: 'Doctor Portal',
    hiLabel: 'डॉक्टर पोर्टल',
    email: 'dr.sharma@medicare.demo',
    desc: 'OPD schedule, AI intake summaries & digital Rx composer',
    icon: Stethoscope,
  },
  {
    id: 'reception',
    label: 'Reception Desk',
    hiLabel: 'रिसेप्शन डेस्क',
    email: 'reception@medicare.demo',
    desc: 'Walk-in patients, slot booking & MK kiosk token slips',
    icon: ClipboardCheck,
  },
  {
    id: 'superadmin',
    label: 'SuperAdmin',
    hiLabel: 'सुपरएडमिन',
    email: 'superadmin@medicare.demo',
    desc: 'Doctor verification, staff provisioning & analytics',
    icon: ShieldCheck,
  },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { language } = useLanguage();
  const navigate = useNavigate();

  const [selectedRole, setSelectedRole] = useState<string>('patient');
  const [email, setEmail] = useState('patient1@medicare.demo');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const isHi = language === 'hi';

  const handleSelectRole = (roleId: string, demoEmail: string) => {
    setSelectedRole(roleId);
    setEmail(demoEmail);
    setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      const user = await login(email, password);
      navigate(getRoleHomePath(user.role), { replace: true });
    } catch (err: any) {
      setError(err.message || 'Sign in failed. Please verify your credentials.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto py-4 sm:py-6">
      <div className="grid grid-cols-1 lg:grid-cols-12 rounded-3xl overflow-hidden border border-slate-200 shadow-lg bg-white">
        {/* Left Visual Welcome Panel */}
        <div className="lg:col-span-5 bg-gradient-to-br from-brand-800 via-brand-900 to-slate-900 text-white p-7 sm:p-9 flex flex-col justify-between gap-8">
          <div className="space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/20 text-xs font-bold text-brand-200">
              <HeartPulse className="w-4 h-4 text-brand-300" />
              <span>MediCare OPD • Academic Prototype</span>
            </div>

            <div className="space-y-2.5">
              <h1 className="text-2xl sm:text-3xl font-black tracking-tight leading-snug">
                {isHi ? 'आपकी ओपीडी स्वास्थ्य यात्रा, अब आसान' : 'Your Hospital OPD Visit, Simplified'}
              </h1>
              <p className="text-xs sm:text-sm text-brand-100/90 leading-relaxed">
                {isHi
                  ? 'ऑनलाइन 15-मिनट स्लॉट बुक करें, अपने फ़ोन या अस्पताल की डिजिटल मशीन पर लक्षण बताएं, और डॉक्टर से डिजिटल प्रिस्क्रिप्शन प्राप्त करें।'
                  : 'Book 15-minute consultations online, complete guided symptom intake at home or on our hospital lobby machine, and receive printable digital prescriptions.'}
              </p>
            </div>

            <div className="space-y-3.5 pt-2">
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-xl bg-white/10 flex items-center justify-center shrink-0 mt-0.5">
                  <CalendarClock className="w-4 h-4 text-brand-300" />
                </div>
                <div>
                  <p className="text-xs font-extrabold text-white">15-Minute OPD Slot Scheduling</p>
                  <p className="text-[11px] text-brand-100/75">
                    Pick approved physicians by specialty with real-time slot availability.
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-xl bg-white/10 flex items-center justify-center shrink-0 mt-0.5">
                  <MonitorCheck className="w-4 h-4 text-brand-300" />
                </div>
                <div>
                  <p className="text-xs font-extrabold text-white">Online or Lobby Kiosk Interview</p>
                  <p className="text-[11px] text-brand-100/75">
                    Answer in English or Hindi—or generate a one-time MK code for the hospital kiosk.
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-xl bg-white/10 flex items-center justify-center shrink-0 mt-0.5">
                  <FileText className="w-4 h-4 text-brand-300" />
                </div>
                <div>
                  <p className="text-xs font-extrabold text-white">Delivered Summary &amp; Digital Rx PDF</p>
                  <p className="text-[11px] text-brand-100/75">
                    Your structured history reaches the doctor automatically before consultation.
                  </p>
                </div>
              </div>
            </div>
          </div>

          <div className="space-y-2.5 pt-4 border-t border-white/15">
            <Link
              to="/kiosk"
              className="w-full py-2.5 px-4 rounded-xl bg-white/10 hover:bg-white/20 border border-white/20 text-xs font-bold text-white flex items-center justify-between transition-colors"
            >
              <span className="inline-flex items-center gap-2">
                <MonitorCheck className="w-4 h-4 text-brand-300" />
                <span>Have a Reception / Kiosk Slip Code?</span>
              </span>
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/register/patient"
              className="w-full py-2.5 px-4 rounded-xl bg-brand-400 hover:bg-brand-300 text-brand-950 text-xs font-extrabold flex items-center justify-between transition-colors"
            >
              <span className="inline-flex items-center gap-2">
                <UserPlus className="w-4 h-4" />
                <span>New Patient? Create Free Account</span>
              </span>
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>

        {/* Right Sign-In Form */}
        <div className="lg:col-span-7 p-6 sm:p-9 space-y-6">
          <div className="space-y-1">
            <h2 className="text-xl sm:text-2xl font-black text-slate-900">
              {isHi ? 'मेडीकेयर पोर्टल लॉगिन' : 'Sign In to Your Portal'}
            </h2>
            <p className="text-xs text-slate-500">
              {isHi
                ? 'नीचे अपनी भूमिका चुनें या अपना पंजीकृत ईमेल व पासवर्ड दर्ज करें।'
                : 'Choose your portal role below or enter your registered account credentials.'}
            </p>
          </div>

          {/* 2x2 Role Switcher Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {ROLE_CARDS.map((card) => {
              const Icon = card.icon;
              const isActive = selectedRole === card.id;
              return (
                <button
                  key={card.id}
                  type="button"
                  onClick={() => handleSelectRole(card.id, card.email)}
                  className={`text-left rounded-2xl border p-3 transition-all flex items-start gap-3 ${
                    isActive
                      ? 'border-brand-600 bg-brand-50/70 ring-2 ring-brand-500/20'
                      : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/70'
                  }`}
                >
                  <div
                    className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 ${
                      isActive ? 'bg-brand-700 text-white' : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-extrabold text-slate-900">
                      {isHi ? card.hiLabel : card.label}
                    </p>
                    <p className="text-[11px] text-slate-500 leading-snug mt-0.5 line-clamp-2">
                      {card.desc}
                    </p>
                  </div>
                </button>
              );
            })}
          </div>

          {/* Restraint local-eval notice */}
          <div className="rounded-xl bg-amber-50 border border-amber-200 px-3.5 py-2.5 text-[11px] text-amber-900 flex items-start gap-2">
            <ShieldAlert className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            <span>
              <strong>Academic Evaluation Mode:</strong> Selecting a role fills its synthetic demo email. Enter the configured demo password for seeded evaluation accounts, or create a new synthetic account below (reception &amp; admin accounts are never provisioned with public passwords).
            </span>
          </div>

          {error && (
            <div role="alert" className="p-3.5 bg-emergency-50 border border-emergency-200 rounded-xl text-emergency-800 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-emergency-600 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="login-email" className="block text-xs font-bold uppercase tracking-wider text-slate-700 mb-1.5">
                {isHi ? 'ईमेल पता' : 'Email Address'}
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="login-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@medicare.demo"
                  className="w-full pl-10 pr-4 py-3 rounded-xl border border-slate-300 text-sm text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                />
              </div>
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-bold uppercase tracking-wider text-slate-700 mb-1.5">
                {isHi ? 'पासवर्ड' : 'Password'}
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="login-password"
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={isHi ? 'अपना पासवर्ड दर्ज करें' : 'Enter your account password'}
                  className="w-full pl-10 pr-11 py-3 rounded-xl border border-slate-300 text-sm text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute right-3 top-1/2 -translate-y-1/2 p-1 rounded-lg text-slate-400 hover:text-slate-700"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full py-3.5 rounded-xl font-extrabold text-sm text-white bg-brand-700 hover:bg-brand-800 disabled:opacity-50 shadow-sm flex items-center justify-center gap-2 transition-all"
            >
              <LogIn className="w-4 h-4" />
              <span>
                {isSubmitting
                  ? 'Signing in...'
                  : isHi
                  ? 'लॉगिन करें'
                  : `Sign In to ${ROLE_CARDS.find((r) => r.id === selectedRole)?.label || 'Portal'}`}
              </span>
            </button>
          </form>

          <div className="pt-4 border-t border-slate-100 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs">
            <Link
              to="/register/patient"
              className="inline-flex items-center gap-1.5 font-bold text-brand-700 hover:text-brand-900"
            >
              <UserPlus className="w-3.5 h-3.5" />
              <span>New Patient Registration</span>
            </Link>
            <Link
              to="/register/doctor"
              className="inline-flex items-center gap-1.5 font-semibold text-slate-600 hover:text-slate-900"
            >
              <Stethoscope className="w-3.5 h-3.5" />
              <span>Doctor Registration (Requires Approval)</span>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
