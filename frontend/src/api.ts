import axios from "axios";

const TOKEN_KEY = "ade_token";

// sessionStorage is cleared when the tab closes.
export const getToken = () => sessionStorage.getItem(TOKEN_KEY);
export const setToken = (token: string) => sessionStorage.setItem(TOKEN_KEY, token);
export const clearToken = () => sessionStorage.removeItem(TOKEN_KEY);

export const api = axios.create({ baseURL: "/api/v1", timeout: 90_000 });

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // An expired token sends the user back to the login page.
    if (error.response?.status === 401 && getToken()) {
      clearToken();
      window.location.assign("/login");
    }
    return Promise.reject(error);
  },
);

/** Turn any API error into one readable sentence. */
export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((item) => `${item.loc?.at(-1)}: ${item.msg}`).join("; ");
    }
    if (!error.response || error.response.status >= 500) {
      return "Cannot reach the server. Is the backend running?";
    }
  }
  return "Something went wrong";
}