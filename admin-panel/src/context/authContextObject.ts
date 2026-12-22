import { createContext } from 'react';

// Split out of AuthContext.tsx: a file exporting both a component
// (AuthProvider) and a non-component value (the context object itself)
// breaks Vite's Fast Refresh (react-refresh/only-export-components).
export interface User {
  id: string;
  username: string;
  email: string;
  is_admin: boolean;
}

export interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextType | undefined>(undefined);
