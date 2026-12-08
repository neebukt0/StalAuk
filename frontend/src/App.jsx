import { Navigate, Route, Routes } from 'react-router-dom'
import AuctionPage from './AuctionPage'
import AuthPage from './AuthPage'
import Navbar from './Navbar'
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
    <>
      <Navbar />
      <Routes>
        <Route path="/" element={<Navigate to="/auction" replace />} />
        <Route path="/auction" element={<AuctionPage />} />
        <Route
          path="/register"
          element={<AuthPage mode="register" onSubmit={submitAndStore(registerUser)} />}
        />
        <Route
          path="/login"
          element={<AuthPage mode="login" onSubmit={submitAndStore(loginUser)} />}
        />
        <Route path="*" element={<Navigate to="/auction" replace />} />
      </Routes>
    </>
  )
}
