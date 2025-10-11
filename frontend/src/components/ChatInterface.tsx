import { useState, useRef, useEffect } from 'react';
import {
  Box,
  TextField,
  IconButton,
  Paper,
  Typography,
  CircularProgress,
  Container,
} from '@mui/material';
import SendIcon from '@mui/icons-material/Send';
import ChatMessage from './ChatMessage';
import axios from 'axios';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  sources?: Array<{
    document_title: string;
    page: number;
    similarity: number;
  }>;
}

export default function ChatInterface() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;

    const userMessage = input.trim();
    setInput('');

    // Add user message
    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setLoading(true);

    try {
      // Try V2 streaming endpoint first, fallback to regular endpoint
      const response = await fetch('http://localhost:8000/api/v2/chat/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: userMessage,
          top_k: 3,
        }),
      });

      if (!response.ok) {
        throw new Error('Network response was not ok');
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        // Fallback to regular API call if streaming not available
        const regularResponse = await fetch('http://localhost:8000/api/v2/chat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            message: userMessage,
            top_k: 3,
          }),
        });
        
        if (!regularResponse.ok) {
          throw new Error('API response was not ok');
        }
        
        const result = await regularResponse.json();
        
        setMessages((prev) => {
          const newMessages = [...prev];
          const lastMessage = newMessages[newMessages.length - 1];
          if (lastMessage.role === 'assistant') {
            lastMessage.content = result.answer;
            lastMessage.sources = result.sources;
          }
          return newMessages;
        });
        
        setLoading(false);
        return;
      }

      // Add empty assistant message that we'll update
      let currentContent = '';
      let currentSources: any[] = [];
      
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: '',
          sources: [],
        },
      ]);

      while (true) {
        const { done, value } = await reader.read();
        
        if (done) {
          break;
        }

        // Decode the chunk
        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.substring(6));
              console.log('Received data:', data);
              
              if (data.type === 'sources') {
                // Store sources for later
                currentSources = data.data || data.sources || [];
                console.log('Sources received:', currentSources);
              } else if (data.type === 'metadata') {
                // Handle metadata
                console.log('Metadata:', data.data);
              } else if (data.type === 'content') {
                // Append to content
                currentContent += data.content || data.text || '';
                console.log('Content received:', data.content);
                
                // Update message in real-time
                setMessages((prev) => {
                  const newMessages = [...prev];
                  const lastMessage = newMessages[newMessages.length - 1];
                  if (lastMessage.role === 'assistant') {
                    lastMessage.content = currentContent;
                    lastMessage.sources = currentSources;
                  }
                  return newMessages;
                });
              } else if (data.type === 'error') {
                console.error('Stream error:', data.error);
                currentContent = 'Sorry, I encountered an error. Please try again.';
                setMessages((prev) => {
                  const newMessages = [...prev];
                  const lastMessage = newMessages[newMessages.length - 1];
                  if (lastMessage.role === 'assistant') {
                    lastMessage.content = currentContent;
                  }
                  return newMessages;
                });
              } else if (data.type === 'done') {
                // Stream completed
                console.log('Stream completed');
                break;
              }
            } catch (e) {
              console.error('Error parsing SSE:', e);
            }
          }
        }
      }
    } catch (error) {
      console.error('Error:', error);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: 'Sorry, I encountered an error. Please try again.',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <Container maxWidth="md" sx={{ height: '100vh', display: 'flex', flexDirection: 'column', py: 2 }}>
      {/* Header */}
      <Paper elevation={3} sx={{ p: 2, mb: 2 }}>
        <Typography variant="h5" component="h1" gutterBottom>
          🤖 Tesla Assistant
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Ask me anything about your Tesla Model Y!
        </Typography>
      </Paper>

      {/* Messages Area */}
      <Paper
        elevation={3}
        sx={{
          flex: 1,
          p: 2,
          overflow: 'auto',
          mb: 2,
          bgcolor: 'grey.50',
        }}
      >
        {messages.length === 0 ? (
          <Box
            sx={{
              height: '100%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <Typography variant="body1" color="text.secondary">
              Start a conversation! Try asking "How to charge the Tesla?"
            </Typography>
          </Box>
        ) : (
          <>
            {messages.map((message, index) => (
              <ChatMessage
                key={index}
                role={message.role}
                content={message.content}
                sources={message.sources}
              />
            ))}
            {loading && messages[messages.length - 1]?.role === 'user' && (
              <Box sx={{ display: 'flex', justifyContent: 'flex-start', mb: 2 }}>
                <Paper elevation={2} sx={{ p: 2, bgcolor: 'grey.100' }}>
                  <CircularProgress size={20} />
                  <Typography variant="caption" sx={{ ml: 2 }}>
                    Analyzing your question...
                  </Typography>
                </Paper>
              </Box>
            )}
            <div ref={messagesEndRef} />
          </>
        )}
      </Paper>

      {/* Input Area */}
      <Paper elevation={3} sx={{ p: 2 }}>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <TextField
            fullWidth
            variant="outlined"
            placeholder="Ask a question..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            disabled={loading}
            multiline
            maxRows={3}
          />
          <IconButton
            color="primary"
            onClick={handleSend}
            disabled={!input.trim() || loading}
            sx={{
              bgcolor: 'primary.main',
              color: 'white',
              '&:hover': { bgcolor: 'primary.dark' },
              '&:disabled': { bgcolor: 'grey.300' },
            }}
          >
            <SendIcon />
          </IconButton>
        </Box>
      </Paper>
    </Container>
  );
}

