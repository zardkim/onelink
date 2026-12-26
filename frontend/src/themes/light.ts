import { Sun } from '@lucide/vue';
import type { Theme } from './types';

export default {
  id: 'light',
  name: '라이트',
  icon: Sun,
  order: 1,
  scheme: 'light',
  bar: ['#2447d8'],
  page: ['#e8ebf2'],
  colors: {
    bg: '#ffffff',
    soft: '#f2f4f9',
    ink: '#17181c',
    muted: '#555b68',
    line: '#d0d5e0',
    accent: '#2447d8',
    on: '#ffffff',
    bad: '#b42318',
    warn: '#7d5000',
    shade: 'rgba(20, 22, 30, 0.45)',
  },
} satisfies Theme;
