// Firebase setup. If the VITE_FIREBASE_* variables are missing, `firebaseEnabled`
// is false and the app falls back to dev sign-in (works with the backend's
// ALLOW_DEV_AUTH setting).
import { initializeApp } from 'firebase/app'
import { GoogleAuthProvider, getAuth } from 'firebase/auth'

const config = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
}

export const firebaseEnabled = Boolean(config.apiKey && config.authDomain && config.projectId)

export const auth = firebaseEnabled ? getAuth(initializeApp(config)) : null
export const googleProvider = firebaseEnabled ? new GoogleAuthProvider() : null
