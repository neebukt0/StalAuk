import { Link, useNavigate } from 'react-router-dom'
import { getStoredToken, storeToken } from './api'
import './Navbar.css'

export default function Navbar() {
  const navigate = useNavigate()
  const authenticated = Boolean(getStoredToken())

  function handleLogout() {
    storeToken(null)
    navigate('/login')
  }

  return (
    <header className="navbar">
      <Link className="brand" to="/auction">
        StalAuk
      </Link>
      <nav>
        <Link to="/auction">Аукцион</Link>
        {authenticated ? (
          <button type="button" className="nav-button" onClick={handleLogout}>
            Выйти
          </button>
        ) : (
          <>
            <Link to="/login">Войти</Link>
            <Link to="/register">Регистрация</Link>
          </>
        )}
      </nav>
    </header>
  )
}
