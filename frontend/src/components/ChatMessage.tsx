import { Box, Paper, Typography, Chip } from '@mui/material';

interface Source {
  document_title?: string;
  page: number;
  similarity?: number;
  type?: string;
}

interface ChatMessageProps {
  role: 'user' | 'assistant';
  content: string;
  sources?: Source[];
}

export default function ChatMessage({ role, content, sources }: ChatMessageProps) {
  const isUser = role === 'user';

  return (
    <Box
      sx={{
        display: 'flex',
        justifyContent: isUser ? 'flex-end' : 'flex-start',
        mb: 2,
      }}
    >
      <Paper
        elevation={2}
        sx={{
          p: 2,
          maxWidth: '70%',
          bgcolor: isUser ? 'primary.light' : 'grey.100',
          color: isUser ? 'white' : 'text.primary',
        }}
      >
        <Typography variant="body1" sx={{ whiteSpace: 'pre-wrap' }}>
          {content}
        </Typography>

        {sources && sources.length > 0 && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="caption" sx={{ display: 'block', mb: 1, opacity: 0.8 }}>
              Sources:
            </Typography>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
              {sources.map((source, index) => (
                <Chip
                  key={index}
                  label={`Page ${source.page}`}
                  size="small"
                  variant="outlined"
                  sx={{ bgcolor: 'background.paper' }}
                  title={`Similarity: ${(source.similarity * 100).toFixed(0)}%`}
                />
              ))}
            </Box>
          </Box>
        )}
      </Paper>
    </Box>
  );
}

