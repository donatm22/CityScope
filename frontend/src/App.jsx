import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import LoginPage from './auth/LoginPage.jsx'
import LandingPage from './landing/LandingPage.jsx'
import NotFoundPage from './shared/NotFoundPage.jsx'
import './shared/ui.css'

const DashboardPage = lazy(() => import('./dashboard/DashboardPage.jsx'))
// The old pages are now panels of one dashboard.
const OLD_PATHS = ['scenarios', 'map', 'simulation', 'analysis']

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route index element={<LandingPage />} />
        <Route path="app" element={
          <Suspense fallback={<p role="status" className="page-loading">Duke hapur harten…</p>}>
            <DashboardPage />
          </Suspense>
        } />
        <Route path="login" element={<LoginPage />} />
        {OLD_PATHS.map((path) => (
          <Route key={path} path={path} element={<Navigate to="/app" replace />} />
        ))}
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
