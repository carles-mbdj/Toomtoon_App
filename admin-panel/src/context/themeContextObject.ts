import { createContext } from 'react';

// Split out of ThemeContext.tsx: a file exporting both a component
// (ThemeProvider) and a non-component value (the context object itself)
// breaks Vite's Fast Refresh (react-refresh/only-export-components).
export type Theme = 'dark' | 'light';

export interface ThemeContextType {
  theme: Theme;
  toggleTheme: () => void;
  isDark: boolean;
}

export const ThemeContext = createContext<ThemeContextType | null>(null);
