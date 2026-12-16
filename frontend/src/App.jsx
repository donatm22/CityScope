import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import AnalysisPage from './analysis/AnalysisPage.jsx'
import LoginPage from './auth/LoginPage.jsx'
import ScenariosPage from './scenarios/ScenariosPage.jsx'
import Layout from './shared/Layout.jsx'
import NotFoundPage from './shared/NotFoundPage.jsx'
import SimulationPage from './simulation/SimulationPage.jsx'

const MapPage = lazy(() => import('./map/MapPage.jsx'))

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Navigate to="/scenarios" replace />} />
          <Route path="scenarios" element={<ScenariosPage />} />
          <Route path="map" element={
            <Suspense fallback={<p role="status">Duke ngarkuar hartën…</p>}>
              <MapPage />
            </Suspense>
          } />
          <Route path="simulation" element={<SimulationPage />} />
          <Route path="analysis" element={<AnalysisPage />} />
          <Route path="login" element={<LoginPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
