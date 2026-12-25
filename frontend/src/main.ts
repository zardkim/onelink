import '@fontsource/ibm-plex-sans-kr/400.css';
import '@fontsource/ibm-plex-sans-kr/500.css';
import '@fontsource/ibm-plex-sans-kr/600.css';
import '@fontsource/ibm-plex-sans-kr/700.css';
import './styles.css';
import { createApp } from 'vue';
import App from './App.vue';
import { router } from './router';
import { loadSession, notify } from './store';
import { applyTheme, savedTheme } from './themes';

applyTheme(savedTheme());
await loadSession().catch(notify);
createApp(App).use(router).mount('#app');
