import '@fontsource/ibm-plex-sans-kr/400.css';
import '@fontsource/ibm-plex-sans-kr/500.css';
import '@fontsource/ibm-plex-sans-kr/600.css';
import '@fontsource/ibm-plex-sans-kr/700.css';
import './styles.css';
import { createApp } from 'vue';
import App from './App.vue';
import { startWorker } from './install';
import { router } from './router';
import { loadSession, watchConnection } from './store';
import { applyTheme, savedTheme } from './themes';

applyTheme(savedTheme());
await loadSession();
watchConnection();
createApp(App).use(router).mount('#app');
startWorker();
