import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { ConfigProvider, Layout } from 'antd'
import Dashboard from './pages/Dashboard'
import ConfigPage from './pages/ConfigPage'
import ResultsPage from './pages/ResultsPage'
import VisualizationPage from './pages/VisualizationPage'
import AboutPage from './pages/AboutPage'
import WorkflowPage from './pages/WorkflowPage'
import GeneDrugPage from './pages/GeneDrugPage'
import AppHeader from './components/AppHeader'

const { Content } = Layout

const theme = {
  token: {
    colorPrimary: '#7c4dff',
    borderRadius: 6,
  },
}

function App() {
  return (
    <ConfigProvider theme={theme}>
      <BrowserRouter>
        <Layout style={{ minHeight: '100vh' }}>
          <AppHeader />
          <Content style={{ padding: '0', background: '#0a0e17' }}>
            <Routes>
              <Route path="/" element={<Navigate to="/genedrug" replace />} />
              <Route path="/genedrug" element={<GeneDrugPage />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/config" element={<ConfigPage />} />
              <Route path="/results" element={<ResultsPage />} />
              <Route path="/visualization" element={<VisualizationPage />} />
              <Route path="/about" element={<AboutPage />} />
              <Route path="/workflow" element={<WorkflowPage />} />
            </Routes>
          </Content>
        </Layout>
      </BrowserRouter>
    </ConfigProvider>
  )
}

export default App
