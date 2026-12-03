import type { CapacitorConfig } from '@capacitor/cli';

// Native iPhone and Android projects are added later (needs Xcode / Android Studio).
const config: CapacitorConfig = {
  appId: 'com.wickedsorted.app',
  appName: 'Wicked Sorted',
  webDir: 'dist',
};

export default config;
