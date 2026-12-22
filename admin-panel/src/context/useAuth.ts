import { useContext } from 'react';
import { AuthContext } from './authContextObject';

// Split out of AuthContext.tsx: a file exporting both a component
// (AuthProvider) and a plain function (this hook) breaks Vite's Fast
// Refresh (react-refresh/only-export-components).
export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
};
