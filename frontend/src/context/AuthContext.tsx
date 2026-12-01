import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { registerAuthFailureHandler, setAuthTokens } from '@/api/client'
import { authService } from '@/services/authService'
import type { AuthUser } from '@/types'

interface AuthContextValue {
  user: AuthUser | null
  isLoading: boolean
  isAuthenticated: boolean
  login: (email: string, password: string) => Promise<AuthUser>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    registerAuthFailureHandler(() => {
      setAuthTokens(null, null)
      setUser(null)
    })

    let cancelled = false
    const bootstrap = async () => {
      try {
        const res = await authService.refresh()
        if (!cancelled) {
          setAuthTokens(res.accessToken, res.csrfToken)
          setUser(res.user)
        }
      } catch {
        if (!cancelled) {
          setAuthTokens(null, null)
          setUser(null)
        }
      } finally {
        if (!cancelled) setIsLoading(false)
      }
    }
    bootstrap()
    return () => {
      cancelled = true
    }
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const res = await authService.login({ email, password })
    setAuthTokens(res.accessToken, res.csrfToken)
    setUser(res.user)
    return res.user
  }, [])

  const logout = useCallback(async () => {
    try {
      await authService.logout()
    } catch {
      // ignore
    } finally {
      setAuthTokens(null, null)
      setUser(null)
    }
  }, [])

  const refreshUser = useCallback(async () => {
    const profile = await authService.me()
    setUser(profile)
  }, [])

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: Boolean(user),
        login,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
