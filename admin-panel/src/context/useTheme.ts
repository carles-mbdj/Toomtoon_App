import { useContext } from 'react';
import { ThemeContext } from './themeContextObject';

// Split out of ThemeContext.tsx: a file exporting both a component
// (ThemeProvider) and a plain function (this hook) breaks Vite's Fast
// Refresh (react-refresh/only-export-components).
export const useTheme = () => {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error('useTheme must be used within ThemeProvider');
  }
  return context;
};
