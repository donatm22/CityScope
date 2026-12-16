import { NavLink, Outlet } from 'react-router'
import './Layout.css'

function Layout() {
  return (
    <>
      <header className="layout-header">
        <span className="layout-brand">CityScope</span>
        <nav className="layout-nav" aria-label="Faqet">
          <NavLink to="/scenarios">Skenaret</NavLink>
          <NavLink to="/map">Harta</NavLink>
          <NavLink to="/simulation">Simulimi</NavLink>
          <NavLink to="/analysis">Analiza</NavLink>
        </nav>
      </header>
      <main className="layout-main">
        <Outlet />
      </main>
    </>
  )
}

export default Layout
