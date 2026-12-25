import type { Theme } from './types';

export default {
  id: 'dark',
  name: '다크',
  order: 2,
  scheme: 'dark',
  colors: {
    bg: '#15161a',
    soft: '#212329',
    ink: '#eeeef0',
    muted: '#a9acb5',
    line: '#353840',
    accent: '#9aaeff',
    on: '#10131f',
    bad: '#ff9d8f',
    warn: '#f0c068',
    shade: 'rgba(0, 0, 0, 0.6)',
  },
} satisfies Theme;
