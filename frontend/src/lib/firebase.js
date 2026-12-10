// Firebase setup. Config comes from VITE_FIREBASE_* at build time, or from the
// server's /api/config/ at run time (main.jsx loads it before the app starts).
// With neither, `firebaseEnabled` is false and the app uses dev sign-in, which
// works with the backend's ALLOW_DEV_AUTH setting.
import { initializeApp } from 'firebase/app'
import { GoogleAuthProvider, getAuth } from 'firebase/auth'

const fromBuild = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
}
const config = fromBuild.apiKey ? fromBuild : window.__BISONWORDS_CONFIG__?.firebase || {}

export const firebaseEnabled = Boolean(config.apiKey && config.authDomain && config.projectId)

export const auth = firebaseEnabled ? getAuth(initializeApp(config)) : null
export const googleProvider = firebaseEnabled ? new GoogleAuthProvider() : null
