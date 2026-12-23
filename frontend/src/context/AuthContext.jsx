import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    localStorage.removeItem("collabdocs_token");
    setUser(null);
  }, []);

  useEffect(() => {
    window.addEventListener("collabdocs:unauthorized", logout);
    return () => window.removeEventListener("collabdocs:unauthorized", logout);
  }, [logout]);

  useEffect(() => {
    const token = localStorage.getItem("collabdocs_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api.get("/auth/me")
      .then(({ data }) => setUser(data))
      .catch(() => {
        localStorage.removeItem("collabdocs_token");
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email, password) => {
    const { data } = await api.post("/auth/login", { email, password });
    localStorage.setItem("collabdocs_token", data.access_token);
    const currentUser = await api.get("/auth/me");
    setUser(currentUser.data);
  };

  const value = useMemo(() => ({ user, loading, login, logout }), [user, loading, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
