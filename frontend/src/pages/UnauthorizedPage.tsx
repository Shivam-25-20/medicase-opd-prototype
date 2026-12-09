import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, Home } from 'lucide-react';
import { useAuth, getRoleHomePath } from '../hooks/useAuth';

export const UnauthorizedPage: React.FC = () => {
  const { user } = useAuth();
  const homePath = user ? getRoleHomePath(user.role) : '/';

  return (
    <div className="max-w-md mx-auto py-16 text-center space-y-4">
      <div className="w-16 h-16 rounded-2xl bg-emergency-50 text-emergency-600 mx-auto flex items-center justify-center">
        <ShieldAlert className="w-9 h-9" />
      </div>
      <h1 className="text-2xl font-black text-slate-900">Access Restricted</h1>
      <p className="text-xs sm:text-sm text-slate-600">
        Your signed-in role does not have permission to open this portal.
      </p>
      <Link
        to={homePath}
        className="inline-flex items-center gap-2 px-5 py-2.5 bg-brand-700 hover:bg-brand-800 text-white rounded-xl text-xs font-bold shadow-xs"
      >
        <Home className="w-4 h-4" />
        <span>Return to My Portal</span>
      </Link>
    </div>
  );
};
