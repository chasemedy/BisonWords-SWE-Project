import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { onAuthStateChanged, signInWithPopup, signOut as fbSignOut } from 'firebase/auth'
import { auth, firebaseEnabled, googleProvider } from './firebase'
import { api, setTokenProvider } from './api'

const AuthContext = createContext(null)
const DEV_KEY = 'bisonwords.devName'

export function AuthProvider({ children }) {
  const [profile, setProfile] = useState(null)
  const [ready, setReady] = useState(false)
  const [devName, setDevName] = useState(() => localStorage.getItem(DEV_KEY))

  const refreshProfile = useCallback(async () => {
    try {
      setProfile(await api.get('/me/'))
    } catch {
      setProfile(null)
    }
  }, [])

  useEffect(() => {
    if (firebaseEnabled) {
      return onAuthStateChanged(auth, async (user) => {
        setTokenProvider(user ? async () => `Bearer ${await user.getIdToken()}` : null)
        if (user) await refreshProfile()
        else setProfile(null)
        setReady(true)
      })
    }
    setTokenProvider(devName ? async () => `Dev ${devName}` : null)
    const done = devName ? refreshProfile() : Promise.resolve(setProfile(null))
    done.finally(() => setReady(true))
  }, [devName, refreshProfile])

  const signIn = useCallback(async (name) => {
    if (firebaseEnabled) {
      await signInWithPopup(auth, googleProvider)
      return
    }
    const clean = (name || '').trim().slice(0, 40)
    if (!clean) return
    localStorage.setItem(DEV_KEY, clean)
    setDevName(clean)
  }, [])

  const signOut = useCallback(async () => {
    if (firebaseEnabled) await fbSignOut(auth)
    localStorage.removeItem(DEV_KEY)
    setDevName(null)
    setProfile(null)
  }, [])

  const value = useMemo(
    () => ({ profile, ready, signIn, signOut, refreshProfile, firebaseEnabled }),
    [profile, ready, signIn, signOut, refreshProfile],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  return useContext(AuthContext)
}
