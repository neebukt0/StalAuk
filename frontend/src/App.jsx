import { Navigate, Route, Routes } from 'react-router-dom'
import AuthPage from './AuthPage'
import { loginUser, registerUser, storeToken } from './api'
import './App.css'

function submitAndStore(action) {
  return async (payload) => {
    const result = await action(payload)
    storeToken(result.access_token)
    return result.user
  }
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route
        path="/register"
        element={<AuthPage mode="register" onSubmit={submitAndStore(registerUser)} />}
      />
      <Route
        path="/login"
        element={<AuthPage mode="login" onSubmit={submitAndStore(loginUser)} />}
      />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  )
}
