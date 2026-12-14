import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ||
    (import.meta.env.DEV ? 'http://localhost:8000/api' : '/api'),
})

let refreshRequest

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('campusmart_access')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(undefined, async (error) => {
  const request = error.config
  const isAuthRequest = request?.url?.includes('/auth/login/') ||
    request?.url?.includes('/auth/register/') ||
    request?.url?.includes('/auth/refresh/')
  if (error.response?.status !== 401 || !request || request._retry || isAuthRequest) {
    return Promise.reject(error)
  }

  const refresh = localStorage.getItem('campusmart_refresh')
  if (!refresh) {
    localStorage.removeItem('campusmart_access')
    localStorage.removeItem('campusmart_user')
    if (window.location.pathname !== '/login') window.location.assign('/login')
    return Promise.reject(error)
  }

  request._retry = true
  try {
    refreshRequest ||= axios.post(`${api.defaults.baseURL}/auth/refresh/`, { refresh })
    const { data } = await refreshRequest
    localStorage.setItem('campusmart_access', data.access)
    request.headers.Authorization = `Bearer ${data.access}`
    return api(request)
  } catch (refreshError) {
    localStorage.removeItem('campusmart_access')
    localStorage.removeItem('campusmart_refresh')
    localStorage.removeItem('campusmart_user')
    if (window.location.pathname !== '/login') window.location.assign('/login')
    return Promise.reject(refreshError)
  } finally {
    refreshRequest = undefined
  }
})
