import { initializeApp, getApps, FirebaseApp } from 'firebase/app';
import { 
  getAuth, 
  GoogleAuthProvider, 
  signInWithPopup,
  Auth,
  User
} from 'firebase/auth';

// Validate Firebase environment variables
const requiredEnvVars = {
  apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY,
  authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,
  projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID,
  storageBucket: process.env.NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID,
  appId: process.env.NEXT_PUBLIC_FIREBASE_APP_ID,
};

// Check if all required variables are present
const placeholderValues = ['your_api_key_here', 'your_sender_id_here', 'your_app_id_here', 'your_project_id_here'];
const missingVars = Object.entries(requiredEnvVars)
  .filter(([key, value]) => !value || placeholderValues.includes(value as string))
  .map(([key]) => key);

// Show configuration warning only once and only in browser
if (missingVars.length > 0 && typeof window !== 'undefined') {
  const warningShown = sessionStorage.getItem('firebase-config-warning-shown');
  if (!warningShown) {
    console.group('⚠️ Firebase Configuration Required');
    console.error('Missing or invalid Firebase configuration:', missingVars.join(', '));
    console.info('📝 Action required: Update .env.local file with actual Firebase values');
    console.info('🔗 Get values from: Firebase Console → Project Settings → General → Your apps → Web app');
    console.info('📋 Required environment variables:');
    missingVars.forEach(key => {
      // Convert camelCase to SNAKE_CASE
      const snakeCase = key.replace(/([A-Z])/g, '_$1').toUpperCase();
      const envVarName = `NEXT_PUBLIC_FIREBASE_${snakeCase}`;
      console.info(`   • ${envVarName}`);
    });
    console.info('📖 See FIREBASE_SETUP.md for detailed instructions');
    console.groupEnd();
    sessionStorage.setItem('firebase-config-warning-shown', 'true');
  }
}

const firebaseConfig = {
  apiKey: requiredEnvVars.apiKey || '',
  authDomain: requiredEnvVars.authDomain || '',
  projectId: requiredEnvVars.projectId || '',
  storageBucket: requiredEnvVars.storageBucket || '',
  messagingSenderId: requiredEnvVars.messagingSenderId || '',
  appId: requiredEnvVars.appId || '',
};

// Initialize Firebase only if config is valid
let app: FirebaseApp | null = null;
let authInstance: Auth | null = null;

const hasValidConfig = 
  firebaseConfig.apiKey && 
  firebaseConfig.projectId && 
  firebaseConfig.appId &&
  !placeholderValues.includes(firebaseConfig.apiKey) &&
  !placeholderValues.includes(firebaseConfig.appId);

if (!getApps().length && hasValidConfig) {
  try {
    app = initializeApp(firebaseConfig);
    authInstance = getAuth(app);
    if (typeof window !== 'undefined') {
      console.log('✅ Firebase initialized successfully');
    }
  } catch (error) {
    console.error('❌ Failed to initialize Firebase:', error);
  }
} else if (getApps().length) {
  app = getApps()[0];
  authInstance = getAuth(app);
}

// Export auth - will be null if config is invalid
export const auth: Auth | null = authInstance;

// Helper function to check if Firebase is initialized
export const isFirebaseInitialized = (): boolean => {
  return authInstance !== null;
};

// Auth Providers - Google Only
export const googleProvider = new GoogleAuthProvider();

// OAuth Sign In Functions - Google Only
export const signInWithGoogle = async (): Promise<User> => {
  if (!authInstance) {
    const missingList = missingVars.map(key => {
      // Convert camelCase to SNAKE_CASE
      const snakeCase = key.replace(/([A-Z])/g, '_$1').toUpperCase();
      const envVarName = `NEXT_PUBLIC_FIREBASE_${snakeCase}`;
      return `   • ${envVarName}`;
    }).join('\n');
    
    const errorMessage = `Firebase is not initialized.

Please follow these steps:
1. Go to Firebase Console: https://console.firebase.google.com/
2. Select your Firebase project
3. Go to: Project Settings (⚙️) → General → Your apps → Web app
4. Copy the Firebase configuration values
5. Update .env.local file in frontend directory with actual values:
${missingList}
6. Restart the dev server (npm run dev)

📖 See FIREBASE_SETUP.md for detailed instructions`;
    throw new Error(errorMessage);
  }
  try {
    const result = await signInWithPopup(authInstance, googleProvider);
    return result.user;
  } catch (error: any) {
    if (error.code === 'auth/invalid-api-key') {
      throw new Error('Invalid Firebase API key. Please check your .env.local file and ensure NEXT_PUBLIC_FIREBASE_API_KEY is set correctly.');
    }
    throw error;
  }
};

// Get Firebase ID Token
export const getIdToken = async (): Promise<string | null> => {
  if (!authInstance) {
    throw new Error('Firebase is not initialized. Please check your .env.local configuration.');
  }
  const user = authInstance.currentUser;
  if (user) {
    return await user.getIdToken();
  }
  return null;
};

