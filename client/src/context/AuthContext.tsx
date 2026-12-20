import React, { createContext, useContext, useState } from 'react';
import { apiClient, User } from '../api/client';

interface AuthContextValue {
  user: User | null;
  token: string | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  canOptimize: boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('finops_token'));
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem('finops_user');
    return saved ? JSON.parse(saved) : null;
  });

  const login = async (email: string, password: string) => {
    const res = await apiClient.post('/api/auth/login', { email, password });
    const { access_token, user: userData } = res.data;
    localStorage.setItem('finops_token', access_token);
    localStorage.setItem('finops_user', JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
  };

  const logout = () => {
    localStorage.removeItem('finops_token');
    localStorage.removeItem('finops_user');
    setToken(null);
    setUser(null);
  };

  const canOptimize = user?.role === 'FINOPS_ADMIN' || user?.role === 'ENGINEER';

  return (
    <AuthContext.Provider value={{ user, token, login, logout, canOptimize }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextValue => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
};
