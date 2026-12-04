// Auth context — manages the session token + current-user claims.
// JWT is held in memory (per ADR-043 security guidance); the frontend
// never persists tokens to localStorage. Tenant identity and permissions
// come from the backend (login response + /users/me) — the frontend never
// decides authorization.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, type CurrentUser, type LoginResponse, type SwitchTenantResponse } from '../api/client'

interface AuthState {
  user: CurrentUser | null
  isAuthenticated: boolean
  login: (username: string, password: string) => Promise<{ ok: boolean; error?: string }>
  logout: () => Promise<void>
  refreshCurrentUser: () => Promise<void>
  switchTenant: (tenantId: string) => Promise<{ ok: boolean; error?: string }>
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null)

  // P1-3 — a rejected refresh token clears the API tokens; the auth layer must
  // also drop the cached user so the guard redirects instead of rendering a
  // session that no longer exists.
  useEffect(() => {
    api.setAuthFailureHandler(() => setUser(null))
    return () => api.setAuthFailureHandler(null)
  }, [])

  const login = useCallback(async (username: string, password: string) => {
    // H-4: the certified backend LoginRequest (app/api/v1/identity/schemas.py)
    // requires {email, password} — the login input carries the email address.
    const result = await api.post<LoginResponse>('/api/v1/auth/login', { email: username, password })
    if (!result.ok || !result.data) {
      return { ok: false, error: result.error?.message ?? 'Login failed' }
    }
    api.setTokens(result.data.access_token, result.data.refresh_token)
    // Prefer /users/me claims; fall back to login response when unavailable.
    const me = await api.get<CurrentUser>('/api/v1/users/me')
    if (me.ok && me.data) {
      setUser(me.data)
    } else {
      setUser({
        user_id: result.data.user_id,
        username: result.data.username ?? username,
        roles: result.data.roles ?? [],
        permissions: result.data.permissions ?? [],
        tenant_id: result.data.tenant_id ?? null,
      })
    }
    return { ok: true }
  }, [])

  const refreshCurrentUser = useCallback(async () => {
    const me = await api.get<CurrentUser>('/api/v1/users/me')
    if (me.ok && me.data) {
      setUser(me.data)
    }
  }, [])

  const switchTenant = useCallback(async (tenantId: string) => {
    // ADR-027 §7 Option C: the backend issues a FRESH access token carrying
    // the new tenant claim (the refresh token / session carry forward — no
    // new session). Replace the in-memory token, reload the current-user
    // claims, and let consumers rebuild permission/tenant state from the
    // refreshed context (frontend switching is never a filter).
    const r = await api.post<SwitchTenantResponse>('/api/v1/tenants/switch', { tenant_id: tenantId })
    if (!r.ok || !r.data) {
      return { ok: false, error: r.error?.message ?? 'Tenant switch failed' }
    }
    api.setTokens(r.data.access_token, api.getRefreshToken() ?? '')
    await refreshCurrentUser()
    return { ok: true }
  }, [refreshCurrentUser])

  const logout = useCallback(async () => {
    try {
      await api.post('/api/v1/auth/logout')
    } catch {
      // best-effort server logout; always clear local state
    }
    api.clearTokens()
    setUser(null)
  }, [])

  const value = useMemo<AuthState>(
    () => ({
      user,
      isAuthenticated: api.hasToken() && user !== null,
      login,
      logout,
      refreshCurrentUser,
      switchTenant,
    }),
    [user, login, logout, refreshCurrentUser, switchTenant],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return ctx
}
