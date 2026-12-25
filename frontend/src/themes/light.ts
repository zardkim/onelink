import type { Theme } from './types';

export default {
  id: 'light',
  name: '라이트',
  order: 1,
  scheme: 'light',
  colors: {
    bg: '#ffffff',
    soft: '#f4f4f1',
    ink: '#17181c',
    muted: '#5c6068',
    line: '#dededa',
    accent: '#2447d8',
    on: '#ffffff',
    bad: '#b42318',
    warn: '#815300',
    shade: 'rgba(20, 22, 30, 0.45)',
  },
} satisfies Theme;
