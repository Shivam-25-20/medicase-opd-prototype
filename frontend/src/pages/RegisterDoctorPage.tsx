import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Stethoscope, CheckCircle2, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { Specialty } from '../types';

export const RegisterDoctorPage: React.FC = () => {
  const [specialties, setSpecialties] = useState<Specialty[]>([]);
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    specialty_id: 1,
    qualification: 'MBBS, MD',
    license_number: '',
    experience_years: 5,
    fees: 500,
    room_number: 'OPD-105',
    bio: '',
  });
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    api.getSpecialties()
      .then((list) => {
        setSpecialties(list);
        if (list.length > 0) {
          setForm((prev) => ({ ...prev, specialty_id: list[0].id }));
        }
      })
      .catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await api.registerDoctorAccount({
        ...form,
        specialty_id: Number(form.specialty_id),
        experience_years: Number(form.experience_years),
        fees: Number(form.fees),
      });
      setSubmitted(true);
    } catch (err: any) {
      setError(err.message || 'Doctor registration failed.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (submitted) {
    return (
      <div className="max-w-lg mx-auto bg-white rounded-3xl border border-slate-200 p-8 text-center space-y-4 shadow-sm">
        <CheckCircle2 className="w-12 h-12 text-emerald-600 mx-auto" />
        <h2 className="text-xl font-black text-slate-900">Doctor Profile Submitted</h2>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          Your doctor registration is awaiting **SuperAdmin approval**. You can sign in now to view
          your verification status, and appointments will open once approved.
        </p>
        <Link
          to="/login"
          className="inline-block px-6 py-3 bg-brand-700 hover:bg-brand-800 text-white text-xs font-bold rounded-xl"
        >
          Go to Login
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-xl mx-auto space-y-6">
      <div className="text-center space-y-1">
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900">Doctor Registration</h1>
        <p className="text-xs sm:text-sm text-slate-500">
          Submit your clinical profile for SuperAdmin verification before taking OPD consultations.
        </p>
      </div>

      <div className="bg-white rounded-3xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-4">
        {error && (
          <div className="p-3.5 bg-emergency-50 border border-emergency-200 rounded-xl text-emergency-800 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-emergency-600 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold uppercase text-slate-700 mb-1">Full Name *</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                placeholder="Dr. Priya Verma"
                className="w-full rounded-xl border border-slate-300 p-3 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold uppercase text-slate-700 mb-1">Email *</label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                placeholder="dr.verma@medicare.demo"
                className="w-full rounded-xl border border-slate-300 p-3 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold uppercase text-slate-700 mb-1">Password (8+ chars) *</label>
              <input
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                className="w-full rounded-xl border border-slate-300 p-3 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold uppercase text-slate-700 mb-1">Specialty *</label>
              <select
                value={form.specialty_id}
                onChange={(e) => setForm({ ...form, specialty_id: Number(e.target.value) })}
                className="w-full rounded-xl border border-slate-300 p-3 text-sm bg-white"
              >
                {specialties.map((s) => (
                  <option key={s.id} value={s.id}>{s.name}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold uppercase text-slate-700 mb-1">Qualification *</label>
              <input
                type="text"
                required
                value={form.qualification}
                onChange={(e) => setForm({ ...form, qualification: e.target.value })}
                className="w-full rounded-xl border border-slate-300 p-3 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold uppercase text-slate-700 mb-1">Demo License # *</label>
              <input
                type="text"
                required
                value={form.license_number}
                onChange={(e) => setForm({ ...form, license_number: e.target.value })}
                placeholder="DEMO-MCI-2026-01"
                className="w-full rounded-xl border border-slate-300 p-3 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-bold uppercase text-slate-700 mb-1">Experience (Yrs)</label>
              <input
                type="number"
                min={0}
                max={70}
                value={form.experience_years}
                onChange={(e) => setForm({ ...form, experience_years: Number(e.target.value) })}
                className="w-full rounded-xl border border-slate-300 p-3 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold uppercase text-slate-700 mb-1">OPD Fees (INR)</label>
              <input
                type="number"
                min={0}
                value={form.fees}
                onChange={(e) => setForm({ ...form, fees: Number(e.target.value) })}
                className="w-full rounded-xl border border-slate-300 p-3 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold uppercase text-slate-700 mb-1">Room #</label>
              <input
                type="text"
                value={form.room_number}
                onChange={(e) => setForm({ ...form, room_number: e.target.value })}
                className="w-full rounded-xl border border-slate-300 p-3 text-sm"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full py-3.5 rounded-xl font-bold text-sm text-white bg-brand-700 hover:bg-brand-800 shadow-sm flex items-center justify-center gap-2"
          >
            <Stethoscope className="w-4 h-4" />
            <span>{isSubmitting ? 'Submitting...' : 'Submit Doctor Application'}</span>
          </button>
        </form>

        <div className="text-center text-xs text-slate-500 pt-2">
          Already have an account?{' '}
          <Link to="/login" className="font-bold text-brand-700 hover:underline">
            Sign in
          </Link>
        </div>
      </div>
    </div>
  );
};
