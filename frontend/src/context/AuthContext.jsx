import { useState } from 'react'
import { api } from '../services/api'
import { AuthContext } from './authContext'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('campusmart_user')
    if (!saved) return null
    try {
      return JSON.parse(saved)
    } catch {
      localStorage.removeItem('campusmart_user')
      return null
    }
  })

  const login = async (username, password) => {
    const { data } = await api.post('/auth/login/', { username, password })
    localStorage.setItem('campusmart_access', data.access)
    localStorage.setItem('campusmart_refresh', data.refresh)
    try {
      const profile = await api.get('/profile/')
      setUser(profile.data)
      localStorage.setItem('campusmart_user', JSON.stringify(profile.data))
    } catch (error) {
      localStorage.removeItem('campusmart_access')
      localStorage.removeItem('campusmart_refresh')
      throw error
    }
  }

  const register = async (payload) => {
    await api.post('/auth/register/', payload)
  }

  const logout = () => {
    localStorage.removeItem('campusmart_access')
    localStorage.removeItem('campusmart_refresh')
    localStorage.removeItem('campusmart_user')
    setUser(null)
  }

  return <AuthContext.Provider value={{ user, login, register, logout }}>{children}</AuthContext.Provider>
}
