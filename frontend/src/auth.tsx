import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react'
import { api, clearToken, getToken, setToken } from './api'
import type { User } from './types'

interface AuthContextValue {
  user: User | null
  /** True while re-hydrating the user from /auth/me on first load. */
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  signup: (email: string, password: string, name?: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    if (getToken()) {
      api
        .me()
        .then((u) => {
          if (!cancelled) setUser(u)
        })
        .catch(() => clearToken()) // stale/expired token — drop it
        .finally(() => {
          if (!cancelled) setLoading(false)
        })
    } else {
      setLoading(false)
    }
    return () => {
      cancelled = true
    }
  }, [])

  const login = async (email: string, password: string) => {
    const token = await api.login(email, password)
    setToken(token.access_token)
    setUser(await api.me())
  }

  const signup = async (email: string, password: string, name?: string) => {
    const token = await api.signup(email, password, name)
    setToken(token.access_token)
    setUser(await api.me())
  }

  const logout = () => {
    clearToken()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, signup, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}
