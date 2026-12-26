import { Sparkles } from '@lucide/vue';
import type { Theme } from './types';

export default {
  id: 'neon',
  name: '네온',
  icon: Sparkles,
  order: 3,
  scheme: 'dark',
  bar: ['#0e7490', '#4f46e5', '#a21caf'],
  page: ['#0a2f40', '#171a42', '#3d1149'],
  glow: true,
  colors: {
    bg: '#121629',
    soft: '#1f2542',
    ink: '#f1f3ff',
    muted: '#b0b7d6',
    line: '#363e68',
    accent: '#67e8f9',
    on: '#06222b',
    bad: '#ff9d8f',
    warn: '#f0c068',
    shade: 'rgba(4, 6, 18, 0.65)',
  },
} satisfies Theme;
