import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || '/api'
const TOKEN_KEY = 'stalauk_token'

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
})

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function storeToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

api.interceptors.request.use((config) => {
  const token = getStoredToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const data = error.response?.data
    let message = 'Request failed'

    if (data?.detail) {
      if (typeof data.detail === 'string') {
        message = data.detail
      } else if (Array.isArray(data.detail)) {
        message = data.detail.map((item) => item.msg).join(', ')
      }
    } else if (error.message) {
      message = error.message
    }

    const requestError = new Error(message)
    requestError.status = error.response?.status
    return Promise.reject(requestError)
  },
)

export function registerUser(payload) {
  return api.post('/users/register', payload).then((response) => response.data)
}

export function loginUser(payload) {
  return api.post('/users/login', payload).then((response) => response.data)
}

export function getCurrentUser() {
  return api.get('/users/me').then((response) => response.data)
}

export function findItemByName(name) {
  return api.get('/auction/item', { params: { name } }).then((response) => response.data)
}

export function findItemByNamePost(name) {
  return api.post('/auction/item', { name }).then((response) => response.data)
}

export function getItemLots(name, region) {
  return api
    .get('/auction/lots', { params: { name, region } })
    .then((response) => response.data)
}

export function getSearchHistory() {
  return api.get('/auction/history').then((response) => response.data)
}

export function itemIconUrl(path) {
  if (!path) return ''
  if (/^https?:\/\//i.test(path)) return path
  return `${API_BASE}${path.startsWith('/') ? '' : '/'}${path}`
}
