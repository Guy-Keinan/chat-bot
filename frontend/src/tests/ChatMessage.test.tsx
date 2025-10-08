/**
 * Unit tests for ChatMessage component
 */
import React from 'react';
import { render, screen } from '@testing-library/react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import ChatMessage from '../components/ChatMessage';

const theme = createTheme();

const renderWithTheme = (component: React.ReactElement) => {
  return render(
    <ThemeProvider theme={theme}>
      {component}
    </ThemeProvider>
  );
};

describe('ChatMessage', () => {
  it('renders user message correctly', () => {
    const message = {
      role: 'user' as const,
      content: 'What is the tire pressure?',
      sources: []
    };

    renderWithTheme(<ChatMessage {...message} />);

    expect(screen.getByText('What is the tire pressure?')).toBeInTheDocument();
    // User messages don't show "You" label in the component
  });

  it('renders assistant message correctly', () => {
    const message = {
      role: 'assistant' as const,
      content: 'The tire pressure is 42 PSI.',
      sources: []
    };

    renderWithTheme(<ChatMessage {...message} />);

    expect(screen.getByText('The tire pressure is 42 PSI.')).toBeInTheDocument();
    // Assistant messages don't show "Assistant" label in the component
  });

  it('renders sources correctly', () => {
    const message = {
      role: 'assistant' as const,
      content: 'The tire pressure is 42 PSI.',
      sources: [
        {
          document_title: 'manual.pdf',
          page: 1,
          similarity: 0.9
        },
        {
          document_title: 'specs.pdf',
          page: 5,
          similarity: 0.8
        }
      ]
    };

    renderWithTheme(<ChatMessage {...message} />);

    expect(screen.getByText('Page 1')).toBeInTheDocument();
    expect(screen.getByText('Page 5')).toBeInTheDocument();
  });

  it('renders without sources', () => {
    const message = {
      role: 'assistant' as const,
      content: 'Hello!',
      sources: []
    };

    renderWithTheme(<ChatMessage {...message} />);

    expect(screen.getByText('Hello!')).toBeInTheDocument();
    expect(screen.queryByText(/Page \d+/)).not.toBeInTheDocument();
  });

  it('handles long content correctly', () => {
    const longContent = 'A'.repeat(1000);
    const message = {
      role: 'user' as const,
      content: longContent,
      sources: []
    };

    renderWithTheme(<ChatMessage {...message} />);

    expect(screen.getByText(longContent)).toBeInTheDocument();
  });
});
