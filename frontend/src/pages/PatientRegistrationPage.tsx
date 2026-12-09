import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { UserCheck, AlertCircle } from 'lucide-react';
import { useLanguage } from '../hooks/useLanguage';
import { api, setKioskToken } from '../services/api';

const registrationSchema = z.object({
  full_name: z.string().min(2, 'Name must be at least 2 characters').max(100),
  age: z.coerce.number().min(1, 'Age must be between 1 and 125').max(125),
  gender: z.string().min(1, 'Please select a gender'),
  preferred_language: z.enum(['en', 'hi']),
  contact_phone: z.string().optional(),
  emergency_contact_name: z.string().optional(),
  emergency_contact_phone: z.string().optional(),
});

type RegistrationFormData = z.infer<typeof registrationSchema>;

export const PatientRegistrationPage: React.FC = () => {
  const { language, setLanguage, t } = useLanguage();
  const navigate = useNavigate();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<RegistrationFormData>({
    resolver: zodResolver(registrationSchema),
    defaultValues: {
      preferred_language: language,
      gender: 'Male',
      age: 42,
    },
  });

  const selectedLang = watch('preferred_language');

  const onSubmit = async (data: RegistrationFormData) => {
    setIsSubmitting(true);
    setErrorMessage(null);

    if (data.preferred_language !== language) {
      setLanguage(data.preferred_language);
    }

    try {
      const session = await api.startStandaloneKiosk({
        full_name: data.full_name,
        age: data.age,
        gender: data.gender,
        preferred_language: data.preferred_language,
        contact_phone: data.contact_phone || undefined,
        emergency_contact_name: data.emergency_contact_name || undefined,
        emergency_contact_phone: data.emergency_contact_phone || undefined,
        is_synthetic: true,
      });

      setKioskToken(session.kiosk_token || null);
      navigate(`/kiosk/check-in/${session.encounter_id}`);
    } catch (err: any) {
      console.error('Registration failed:', err);
      setErrorMessage(err.message || 'Could not complete registration. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="text-center space-y-2">
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
          {t.registration.title}
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 max-w-md mx-auto">
          {t.registration.subtitle}
        </p>
      </div>

      <div className="bg-white rounded-3xl border border-slate-200 p-6 sm:p-10 shadow-sm space-y-6">
        {errorMessage && (
          <div className="p-4 bg-emergency-50 border border-emergency-200 rounded-xl text-emergency-800 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 text-emergency-600" />
            <span>{errorMessage}</span>
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
          {/* Preferred Language Radio */}
          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
              {t.registration.preferredLanguage}
            </label>
            <div className="grid grid-cols-2 gap-3">
              <label
                className={`p-3.5 rounded-xl border-2 font-semibold text-xs sm:text-sm flex items-center justify-center gap-2 cursor-pointer transition-all ${
                  selectedLang === 'en'
                    ? 'border-brand-600 bg-brand-50 text-brand-900 shadow-2xs'
                    : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                <input
                  type="radio"
                  value="en"
                  {...register('preferred_language')}
                  className="sr-only"
                />
                <span>English (अंग्रेज़ी)</span>
              </label>

              <label
                className={`p-3.5 rounded-xl border-2 font-semibold text-xs sm:text-sm flex items-center justify-center gap-2 cursor-pointer transition-all ${
                  selectedLang === 'hi'
                    ? 'border-brand-600 bg-brand-50 text-brand-900 shadow-2xs'
                    : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                <input
                  type="radio"
                  value="hi"
                  {...register('preferred_language')}
                  className="sr-only"
                />
                <span>हिन्दी (Hindi)</span>
              </label>
            </div>
          </div>

          {/* Full Name */}
          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
              {t.registration.fullName} <span className="text-emergency-500">*</span>
            </label>
            <input
              type="text"
              {...register('full_name')}
              placeholder={t.registration.fullNamePlaceholder}
              className="w-full text-xs sm:text-sm rounded-xl border border-slate-300 p-3.5 text-slate-800 focus:ring-2 focus:ring-brand-500 shadow-2xs"
            />
            {errors.full_name && (
              <p className="text-2xs text-emergency-600 mt-1 font-semibold">{errors.full_name.message}</p>
            )}
          </div>

          {/* Age & Gender */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                {t.registration.age} <span className="text-emergency-500">*</span>
              </label>
              <input
                type="number"
                {...register('age')}
                placeholder={t.registration.agePlaceholder}
                className="w-full text-xs sm:text-sm rounded-xl border border-slate-300 p-3.5 text-slate-800 focus:ring-2 focus:ring-brand-500 shadow-2xs"
              />
              {errors.age && (
                <p className="text-2xs text-emergency-600 mt-1 font-semibold">{errors.age.message}</p>
              )}
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                {t.registration.gender} <span className="text-emergency-500">*</span>
              </label>
              <select
                {...register('gender')}
                className="w-full text-xs sm:text-sm rounded-xl border border-slate-300 p-3.5 text-slate-800 focus:ring-2 focus:ring-brand-500 shadow-2xs bg-white"
              >
                <option value="Male">{t.registration.genderMale}</option>
                <option value="Female">{t.registration.genderFemale}</option>
                <option value="Other">{t.registration.genderOther}</option>
              </select>
            </div>
          </div>

          {/* Phone Numbers */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                {t.registration.phone}
              </label>
              <input
                type="text"
                {...register('contact_phone')}
                placeholder={t.registration.phonePlaceholder}
                className="w-full text-xs sm:text-sm rounded-xl border border-slate-300 p-3.5 text-slate-800 focus:ring-2 focus:ring-brand-500 shadow-2xs"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                {t.registration.emergencyPhone}
              </label>
              <input
                type="text"
                {...register('emergency_contact_phone')}
                placeholder="e.g., 98765-11111"
                className="w-full text-xs sm:text-sm rounded-xl border border-slate-300 p-3.5 text-slate-800 focus:ring-2 focus:ring-brand-500 shadow-2xs"
              />
            </div>
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full py-4 rounded-xl font-bold text-sm sm:text-base text-white bg-brand-700 hover:bg-brand-800 shadow-sm transition-all active:scale-98 flex items-center justify-center gap-2"
          >
            <UserCheck className="w-5 h-5" />
            <span>{isSubmitting ? t.common.loading : t.registration.startKioskBtn}</span>
          </button>
        </form>
      </div>
    </div>
  );
};
