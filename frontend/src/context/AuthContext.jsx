import {
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";

import { authApi } from "../api/auth";
import {
  saveTokens,
  clearTokens,
} from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    const handleExpired = () => {
      clearTokens();
      setUser(null);
    };

    window.addEventListener(
      "auth:expired",
      handleExpired
    );

    async function initialize() {
      try {
        if (
          sessionStorage.getItem("access_token") ||
          sessionStorage.getItem("refresh_token")
        ) {
          const response = await authApi.me();

          if (active) {
            setUser(response.data);
          }
        }
      } catch {
        if (active) {
          clearTokens();
          setUser(null);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    initialize();

    return () => {
      active = false;

      window.removeEventListener(
        "auth:expired",
        handleExpired
      );
    };
  }, []);

  async function login(credentials) {
    const response = await authApi.login(credentials);

    saveTokens(response.data);

    try {
      const profile = await authApi.me();

      setUser(profile.data);

      return profile.data;
    } catch (error) {
      clearTokens();
      setUser(null);
      throw error;
    }
  }

  async function register(data) {
    const response = await authApi.register(data);

    return response.data;
  }

  async function logout() {
    let revoked = false;

    try {
      await authApi.logout();
      revoked = true;
    } finally {
      clearTokens();
      setUser(null);

      if (!revoked) {
        window.alert(
          "Signed out locally. Server session revocation could not be confirmed."
        );
      }
    }
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        register,
        logout,
        isAuthenticated: Boolean(user),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}