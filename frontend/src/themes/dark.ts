import { Moon } from '@lucide/vue';
import type { Theme } from './types';

export default {
  id: 'dark',
  name: '다크',
  icon: Moon,
  order: 2,
  scheme: 'dark',
  bar: ['#24336f'],
  page: ['#0f1117'],
  colors: {
    bg: '#1a1d26',
    soft: '#252a36',
    ink: '#eeeef0',
    muted: '#a9acb5',
    line: '#3a4050',
    accent: '#9aaeff',
    on: '#10131f',
    bad: '#ff9d8f',
    warn: '#f0c068',
    shade: 'rgba(0, 0, 0, 0.6)',
  },
} satisfies Theme;
