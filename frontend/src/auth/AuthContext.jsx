
import {
  createContext,
  useContext,
  useEffect,
  useState
} from "react";

import { api } from "../api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);
  const [authAvailable, setAuthAvailable] = useState(true);

  // Mengambil token CSRF dari backend.
  async function getCsrfHeaders() {
    const response = await api.get("/auth/csrf");

    return {
      "X-CSRF-Token": response.data.csrf_token
    };
  }

  // Memeriksa apakah pengguna sudah memiliki sesi login.
  async function refreshUser() {
    try {
      const response = await api.get("/auth/me");

      const currentUser =
        response.data?.data?.user ??
        response.data?.user ??
        null;

      setUser(currentUser);
      setAuthAvailable(true);

    } catch (error) {
      setUser(null);

      if (error.response?.status === 404) {
        setAuthAvailable(false);
      }
    } finally {
      setChecking(false);
    }
  }

  // Login
  async function login(payload) {
    const headers = await getCsrfHeaders();

    const response = await api.post(
      "/auth/login",
      payload,
      { headers }
    );

    const loggedUser =
      response.data?.data?.user ??
      response.data?.user ??
      null;

    setUser(loggedUser);
    setAuthAvailable(true);

    return response.data;
  }

  // Registrasi
  async function register(payload) {
    const headers = await getCsrfHeaders();

    const response = await api.post(
      "/auth/register",
      payload,
      { headers }
    );

    return response.data;
  }

  // Logout
  async function logout() {
    try {
      const headers = await getCsrfHeaders();

      await api.post(
        "/auth/logout",
        {},
        { headers }
      );
    } finally {
      setUser(null);
    }
  }

  // Pemeriksaan sesi saat aplikasi pertama kali dibuka.
  useEffect(() => {
    refreshUser();
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        checking,
        authAvailable,
        login,
        register,
        logout,
        refreshUser
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// Hook untuk menggunakan autentikasi.
export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error(
      "useAuth harus digunakan di dalam AuthProvider."
    );
  }

  return context;
}
