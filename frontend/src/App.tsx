import { ThemeProvider, createTheme } from '@mui/material/styles'
import CssBaseline from '@mui/material/CssBaseline'
import { Container, Box, Typography } from '@mui/material'
import ChatInterface from './components/ChatInterface'

const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
  },
})

function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Container maxWidth="lg" sx={{ py: 4 }}>
        <Box sx={{ mb: 3, textAlign: 'center' }}>
          <Typography variant="h3" component="h1" gutterBottom>
            🤖 AI Chat Assistant V2
          </Typography>
          <Typography variant="subtitle1" color="text.secondary">
            Multi-Agent System with PDF Knowledge Base
          </Typography>
        </Box>
        
        <ChatInterface />
      </Container>
    </ThemeProvider>
  )
}

export default App

