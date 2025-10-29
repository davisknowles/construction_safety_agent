import React from 'react'
import { Routes, Route } from 'react-router-dom'
import { Box } from '@mui/material'
import {
  Layout,
  Dashboard,
  QueryInterface,
  Analytics,
  DataSources,
} from './components'

function App() {
  return (
    <Box sx={{ display: 'flex', height: '100vh' }}>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/query" element={<QueryInterface />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/data-sources" element={<DataSources />} />
        </Routes>
      </Layout>
    </Box>
  )
}

export default App