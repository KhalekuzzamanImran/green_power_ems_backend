import { createContext, useContext, useEffect, useState } from "react";

import { request } from "../lib/api";

const STORAGE_KEY = "green-power-ems-session";

const AuthContext = createContext(null);

function readStoredSession() {
  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (!raw) {
    return { access: null, refresh: null, user: null };
  }

  try {
    return JSON.parse(raw);
  } catch {
    return { access: null, refresh: null, user: null };
  }
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => readStoredSession());
  const [isBootstrapping, setIsBootstrapping] = useState(true);

  useEffect(() => {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  }, [session]);

  useEffect(() => {
    let cancelled = false;

    async function bootstrap() {
      if (!session.refresh) {
        setIsBootstrapping(false);
        return;
      }

      try {
        await refreshSession();
      } catch {
        if (!cancelled) {
          clearSession();
        }
      } finally {
        if (!cancelled) {
          setIsBootstrapping(false);
        }
      }
    }

    bootstrap();

    return () => {
      cancelled = true;
    };
  }, []);

  function clearSession() {
    setSession({ access: null, refresh: null, user: null });
    window.localStorage.removeItem(STORAGE_KEY);
  }

  function saveSession(nextSession) {
    setSession(nextSession);
  }

  async function login(email, password) {
    const data = await request("/auth/login/", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });

    saveSession({
      access: data.access,
      refresh: data.refresh,
      user: data.user,
    });

    return data;
  }

  async function register(payload) {
    return request("/auth/register/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async function requestVerificationEmail(email) {
    return request("/auth/verify-email/request/", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  }

  async function confirmVerification(uid, token) {
    return request("/auth/verify-email/confirm/", {
      method: "POST",
      body: JSON.stringify({ uid, token }),
    });
  }

  async function requestPasswordReset(email) {
    return request("/auth/password/reset/request/", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  }

  async function confirmPasswordReset(payload) {
    return request("/auth/password/reset/confirm/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async function refreshSession() {
    if (!session.refresh) {
      throw new Error("No refresh token available.");
    }

    const data = await request("/auth/token/refresh/", {
      method: "POST",
      body: JSON.stringify({ refresh: session.refresh }),
    });

    const nextSession = {
      access: data.access,
      refresh: session.refresh,
      user: data.user,
    };

    saveSession(nextSession);
    return nextSession;
  }

  async function authorizedRequest(path, options = {}, attemptRefresh = true) {
    if (!session.access) {
      throw new Error("You must log in first.");
    }

    try {
      return await request(path, {
        ...options,
        headers: {
          Authorization: `Bearer ${session.access}`,
          ...(options.headers || {}),
        },
      });
    } catch (error) {
      if (error.status === 401 && attemptRefresh && session.refresh) {
        try {
          const next = await refreshSession();
          return await request(path, {
            ...options,
            headers: {
              Authorization: `Bearer ${next.access}`,
              ...(options.headers || {}),
            },
          });
        } catch {
          clearSession();
        }
      }

      throw error;
    }
  }

  async function loadProfile() {
    const data = await authorizedRequest("/auth/me/", { method: "GET" });
    saveSession({ ...session, user: data });
    return data;
  }

  async function updateProfile(payload) {
    const data = await authorizedRequest("/auth/me/", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });

    saveSession({ ...session, user: data });
    return data;
  }

  async function changePassword(payload) {
    const data = await authorizedRequest("/auth/password/change/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    clearSession();
    return data;
  }

  async function logout() {
    if (session.refresh) {
      try {
        await authorizedRequest("/auth/logout/", {
          method: "POST",
          body: JSON.stringify({ refresh: session.refresh }),
        });
      } catch {
        // Clear local session regardless of remote outcome.
      }
    }

    clearSession();
  }

  async function logoutAll() {
    const data = await authorizedRequest("/auth/logout-all/", {
      method: "POST",
      body: JSON.stringify({ refresh: session.refresh || "" }),
    });
    clearSession();
    return data;
  }

  const value = {
    access: session.access,
    refresh: session.refresh,
    user: session.user,
    isAuthenticated: Boolean(session.access),
    isBootstrapping,
    login,
    logout,
    logoutAll,
    register,
    requestVerificationEmail,
    confirmVerification,
    requestPasswordReset,
    confirmPasswordReset,
    refreshSession,
    loadProfile,
    updateProfile,
    changePassword,
    authorizedRequest,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider.");
  }

  return context;
}
