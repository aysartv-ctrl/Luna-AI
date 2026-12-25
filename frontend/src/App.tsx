import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { AgentsPage } from './pages/AgentsPage'
import { BusinessPage } from './pages/BusinessPage'
import { ChatPage } from './pages/ChatPage'
import { MemoryPage } from './pages/MemoryPage'
import { PersonalityPage } from './pages/PersonalityPage'
import { ProductivityPage } from './pages/ProductivityPage'
import { ProvidersPage } from './pages/ProvidersPage'
import { FilesPage } from './pages/FilesPage'
import { LoginPage } from './pages/LoginPage'
import { SettingsPage } from './pages/SettingsPage'
import { UsagePage } from './pages/UsagePage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<ChatPage />} />
          <Route path="/memory" element={<MemoryPage />} />
          <Route path="/personality" element={<PersonalityPage />} />
          <Route path="/providers" element={<ProvidersPage />} />
          <Route path="/business" element={<BusinessPage />} />
          <Route path="/productivity" element={<ProductivityPage />} />
          <Route path="/agents" element={<AgentsPage />} />
          <Route path="/files" element={<FilesPage />} />
          <Route path="/usage" element={<UsagePage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
