import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { UserOut, UserRole } from '../types';
import { api, setAuthToken } from '../services/api';

interface AuthContextType {
  user: UserOut | null;
  token: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<UserOut>;
  registerPatient: (payload: any) => Promise<UserOut>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const TOKEN_STORAGE_KEY = 'medicare_integrated_token';

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function getRoleHomePath(role: UserRole): string {
  switch (role) {
    case 'superadmin':
      return '/admin';
    case 'doctor':
      return '/doctor';
    case 'reception':
      return '/reception';
    case 'patient':
    default:
      return '/patient';
  }
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setTokenState] = useState<string | null>(() => {
    const stored = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (stored) {
      setAuthToken(stored);
    }
    return stored;
  });
  const [user, setUser] = useState<UserOut | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(Boolean(token));

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setAuthToken(null);
    setTokenState(null);
    setUser(null);
  }, []);

  const refreshUser = useCallback(async () => {
    const activeToken = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!activeToken) {
      setUser(null);
      setIsLoading(false);
      return;
    }
    setAuthToken(activeToken);
    try {
      const me = await api.getMe();
      setUser(me);
    } catch {
      logout();
    } finally {
      setIsLoading(false);
    }
  }, [logout]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string): Promise<UserOut> => {
    const res = await api.login({ email, password });
    localStorage.setItem(TOKEN_STORAGE_KEY, res.access_token);
    setAuthToken(res.access_token);
    setTokenState(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const registerPatient = async (payload: any): Promise<UserOut> => {
    const res = await api.registerPatientAccount(payload);
    localStorage.setItem(TOKEN_STORAGE_KEY, res.access_token);
    setAuthToken(res.access_token);
    setTokenState(res.access_token);
    setUser(res.user);
    return res.user;
  };

  return (
    <AuthContext.Provider value={{ user, token, isLoading, login, registerPatient, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
};
