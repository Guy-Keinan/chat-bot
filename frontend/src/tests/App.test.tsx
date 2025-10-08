/**
 * Unit tests for App component
 */
import React from 'react';
import { render, screen } from '@testing-library/react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import App from '../App';

const theme = createTheme();

const renderWithTheme = (component: React.ReactElement) => {
  return render(
    <ThemeProvider theme={theme}>
      {component}
    </ThemeProvider>
  );
};

describe('App', () => {
  it('renders without crashing', () => {
    renderWithTheme(<App />);
    expect(screen.getByText('🤖 Tesla Assistant')).toBeInTheDocument();
  });

  it('renders the main heading', () => {
    renderWithTheme(<App />);
    expect(screen.getByRole('heading', { name: '🤖 Tesla Assistant' })).toBeInTheDocument();
  });

  it('renders the description', () => {
    renderWithTheme(<App />);
    expect(screen.getByText('Ask me anything about your Tesla Model Y!')).toBeInTheDocument();
  });

  it('renders the chat interface', () => {
    renderWithTheme(<App />);
    expect(screen.getByPlaceholderText('Ask a question...')).toBeInTheDocument();
  });
});
