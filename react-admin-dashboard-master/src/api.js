import axios from "axios";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "/api/"
).replace(/\/?$/, "/");

// =======================================
// 🔥 API PRINCIPALE
// =======================================

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// =======================================
// 🔐 INTERCEPTOR REQUEST
// =======================================

api.interceptors.request.use(
  (config) => {
    const requestUrl = config.url?.split("?")[0] || "";
    const isAuthenticationRequest = /(?:^|\/)(?:login|token\/refresh)\/?$/.test(requestUrl);

    if (isAuthenticationRequest) {
      config.headers.delete("Authorization");
      return config;
    }

    const token = localStorage.getItem("access");

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  },
  (error) => Promise.reject(error)
);

// =======================================
// 🔄 REFRESH TOKEN AUTO
// =======================================

let isRefreshing = false;
let refreshSubscribers = [];

const subscribeTokenRefresh = (callback) => {
  refreshSubscribers.push(callback);
};

const onRefreshed = (newToken) => {
  refreshSubscribers.forEach((callback) => callback(newToken));
  refreshSubscribers = [];
};

// =======================================
// ⚠️ RESPONSE INTERCEPTOR
// =======================================

api.interceptors.response.use(
  (response) => response,

  async (error) => {
    const originalRequest = error.config;
    const requestUrl = originalRequest?.url?.split("?")[0] || "";
    const isLoginRequest = /(?:^|\/)login\/?$/.test(requestUrl);

    // 🔴 TOKEN EXPIRÉ
    if (
      error.response?.status === 401 &&
      !isLoginRequest &&
      originalRequest &&
      !originalRequest._retry
    ) {
      originalRequest._retry = true;

      if (isRefreshing) {
        return new Promise((resolve) => {
          subscribeTokenRefresh((token) => {
            originalRequest.headers.Authorization = `Bearer ${token}`;
            resolve(api(originalRequest));
          });
        });
      }

      isRefreshing = true;

      try {
        const refresh = localStorage.getItem("refresh");

        const response = await axios.post(
          `${API_BASE_URL}token/refresh/`,
          { refresh }
        );

        const newAccess = response.data.access;

        localStorage.setItem("access", newAccess);

        api.defaults.headers.Authorization = `Bearer ${newAccess}`;

        onRefreshed(newAccess);

        return api(originalRequest);

      } catch (err) {

        localStorage.removeItem("access");
        localStorage.removeItem("refresh");

        window.location.href = "/login";
        return Promise.reject(err);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);

export default api;
