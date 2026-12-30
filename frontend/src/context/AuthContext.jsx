import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, getStoredToken, setStoredToken } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken());
  const [user, setUser] = useState(null);
  const [employeeProfile, setEmployeeProfile] = useState(null);
  const [companyProfile, setCompanyProfile] = useState(null);
  const [loading, setLoading] = useState(Boolean(getStoredToken()));

  const clearAuth = useCallback(() => {
    setStoredToken(null);
    setToken(null);
    setUser(null);
    setEmployeeProfile(null);
    setCompanyProfile(null);
  }, []);

  const refreshMe = useCallback(
    async (explicitToken = null) => {
      const activeToken = explicitToken || getStoredToken();
      if (!activeToken) {
        clearAuth();
        setLoading(false);
        return null;
      }
      try {
        const me = await api.getMe(activeToken);
        setUser(me.user);
        setEmployeeProfile(me.employee_profile || null);
        setCompanyProfile(me.company_profile || null);
        return me;
      } catch (_err) {
        clearAuth();
        return null;
      } finally {
        setLoading(false);
      }
    },
    [clearAuth]
  );

  useEffect(() => {
    refreshMe();
  }, [refreshMe]);

  const applyAuthResponse = useCallback((authData) => {
    setStoredToken(authData.access_token);
    setToken(authData.access_token);
    setUser(authData.user);
    setEmployeeProfile(authData.employee_profile || null);
    setCompanyProfile(authData.company_profile || null);
    setLoading(false);
    return authData;
  }, []);

  const signOut = useCallback(async () => {
    try {
      if (getStoredToken()) {
        await api.logout();
      }
    } catch (_err) {
      // Ignore network errors on stateless JWT logout
    } finally {
      clearAuth();
    }
  }, [clearAuth]);

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        employeeProfile,
        companyProfile,
        loading,
        isAuthenticated: Boolean(user && token),
        setEmployeeProfile,
        setCompanyProfile,
        applyAuthResponse,
        refreshMe,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}
