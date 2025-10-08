# 🤖 RAG Chatbot - Tesla Assistant

A production-ready intelligent chatbot built with **Retrieval-Augmented Generation (RAG)** that combines PDF documents and SQL database queries to provide accurate, context-aware answers about Tesla Model Y.

## 🎯 Overview

This chatbot demonstrates advanced AI techniques by:
- **Semantic Search** through PDF documentation (manuals, specifications)
- **Structured SQL Queries** for precise data retrieval
- **Intelligent Agent Orchestration** that decides which data source to use
- **Real-time Streaming Responses** for ChatGPT-like user experience
- **Smart Caching** for instant repeated queries

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend                            │
│  React + TypeScript + Material-UI + Streaming SSE          │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      │ REST API + SSE
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                       │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │          Agent Orchestrator (Brain)                   │  │
│  │  Classifies queries → Routes to appropriate service  │  │
│  └────────────┬─────────────────────────┬─────────────────┘  │
│               │                         │                    │
│               ▼                         ▼                    │
│  ┌─────────────────────┐    ┌──────────────────────┐       │
│  │  PDF Retrieval      │    │   SQL Service        │       │
│  │  Service            │    │   (Query Catalog)    │       │
│  │  • Embeddings       │    │   • Safe Queries     │       │
│  │  • Cosine Similarity│    │   • Result Cache     │       │
│  └─────────────────────┘    └──────────────────────┘       │
│                                                              │
└──────────────┬───────────────────────────┬───────────────────┘
               │                           │
               ▼                           ▼
     ┌──────────────────┐        ┌─────────────────┐
     │  Vector Storage  │        │   SQLite DB     │
     │  (Embeddings)    │        │  (Vehicle Data) │
     └──────────────────┘        └─────────────────┘
```

---

## ✨ Key Features

### 🧠 Intelligent Query Routing
- **Exact Value Queries** → SQL Database (e.g., "What is the tire pressure?")
- **How-to Questions** → PDF Documents (e.g., "How to charge the Tesla?")
- **Hybrid Queries** → Both sources (e.g., "Explain the battery capacity")

### ⚡ Performance Optimizations
- **SQL Cache**: Instant responses for repeated queries (99% speed improvement)
- **Streaming Responses**: Token-by-token display for better UX
- **Context Optimization**: Smart chunk selection to reduce LLM inference time
- **Time to First Token**: < 1 second for cached queries

### 🔒 Safety & Reliability
- **Query Catalog Pattern**: Predefined SQL queries prevent injection attacks
- **Error Handling**: Graceful fallbacks and user-friendly error messages
- **Comprehensive Logging**: Track agent decisions and performance metrics

### 🧪 Testing
- **Backend**: 42 tests, 95%+ coverage
- **Frontend**: 24 tests, 69.76% coverage
- **Integration Tests**: Full API endpoint testing

---

## 🚀 Quick Start

### 📋 **Prerequisites**

1. **Python 3.11+**
2. **Node.js 18+**
3. **Ollama** - Download from: https://ollama.com

---

### 🔧 **Installation & Running Locally**

#### **1. Clone the Repository**
```bash
git clone <repository-url>
cd chat-bot
```

---

#### **2. Backend Setup**

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# IMPORTANT: Initialize database (must run before starting server!)
python -m app.scripts.populate_vehicle_data

# Download LLM model (one-time setup)
ollama pull llama3.2:1b

# NOTE: PDF upload is done separately after installation (see "Adding PDF Documents" section below)

# Start backend with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Backend will be running on:** `http://localhost:8000`  
**API Docs:** `http://localhost:8000/docs`

---

#### **3. Adding PDF Documents**

Before starting the frontend, upload PDF documents for the chatbot to use.

**Steps:**

1. **Place your PDF files** in `backend/uploads/` directory
2. **Run the upload script** to index them:
   ```bash
   cd backend
   python -m app.scripts.upload_docs
   ```

The system will automatically:
- Parse the PDF documents
- Split them into searchable chunks
- Generate embeddings
- Store everything in the database

**That's it!** The chatbot can now answer questions based on the PDF content.

---

#### **4. Frontend Setup** (in a new terminal)

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

**Frontend will be running on:** `http://localhost:5173`

---

### ✅ **Verify Installation**

1. **Check Backend:**
   - Open: http://localhost:8000/docs
   - You should see the FastAPI documentation

2. **Check Frontend:**
   - Open: http://localhost:5173
   - You should see the Tesla Assistant chat interface

3. **Test a Question:**
   - Ask: "What is the tire pressure?"
   - You should get: "42 PSI for both front and rear tires"

---

### 🛑 **Stopping the Application**

```bash
# Stop backend: Press Ctrl+C in backend terminal
# Stop frontend: Press Ctrl+C in frontend terminal
# Stop Ollama: (optional) Stop the Ollama service
```

---

### 💻 **Development Tips**

**Prerequisites:**
- Python 3.11+
- Node.js 18+
- Ollama (for local LLM)

**Backend Setup:**

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Download LLM model
ollama pull llama3.2:1b

# IMPORTANT: Initialize database (must run before starting server!)
python -m app.scripts.populate_vehicle_data

# Run server with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend runs on `http://localhost:8000`

**Frontend Setup:**

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

Frontend runs on `http://localhost:5173`

---

## 📊 API Endpoints

### Chat Endpoints
- **POST** `/api/chat` - Get complete response
- **POST** `/api/chat/stream` - Get streaming response (SSE)

### Document Management
- **POST** `/api/documents/upload` - Upload PDF document
- **GET** `/api/documents/` - List all documents

### Search
- **POST** `/api/search` - Semantic search in documents

---

## 🧪 Running Tests

### Backend Tests
```bash
cd backend
pytest tests/ -v --cov=app --cov-report=html
```

### Frontend Tests
```bash
cd frontend
npm run test:coverage
```

---

## 📁 Project Structure

```
chat-bot/
├── backend/
│   ├── app/
│   │   ├── api/              # API routes
│   │   ├── services/         # Business logic
│   │   ├── models/           # Database models
│   │   └── scripts/          # Utility scripts
│   ├── tests/                # Test suite
│   └── main.py               # FastAPI entry point
│
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── tests/            # Component tests
│   │   └── App.tsx           # Main app
│   └── package.json
│
├── README.md                 # This file
├── TECHNICAL_OVERVIEW.md     # Detailed technical documentation
└── TESTING.md                # Testing documentation
```

---

## 🎨 Tech Stack

### Backend
- **FastAPI**: Modern, fast web framework
- **SQLAlchemy**: SQL toolkit and ORM
- **Ollama**: Local LLM inference
- **Sentence-Transformers**: Text embeddings
- **PyPDF**: PDF parsing
- **Pydantic**: Data validation

### Frontend
- **React 18**: UI library
- **TypeScript**: Type safety
- **Material-UI**: Component library
- **React Query**: Server state management
- **Jest**: Testing framework

---

## 📈 Performance Metrics

### Response Times
- **SQL Queries (Cached)**: < 0.001s (99% improvement)
- **SQL Queries (Uncached)**: 0.1-0.5s
- **PDF Queries**: 2-5s (depending on LLM)
- **Hybrid Queries**: 3-8s

### Accuracy
- **Query Classification**: 95%+ accuracy
- **SQL Results**: 100% accuracy (predefined queries)
- **PDF Retrieval**: Top-3 chunks, 85%+ relevance

---

## 🔧 Configuration

### Environment Variables
Create `.env` file in backend:
```
DATABASE_URL=sqlite:///./chatbot.db
LLM_MODEL=llama3.2:1b
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### Customization
- **LLM Model**: Change in `backend/app/services/agent_service.py`
- **Chunk Size**: Adjust in `backend/app/services/retrieval_service.py`
- **Cache TTL**: Configure in `backend/app/services/cache_service.py`

---

## 🐛 Troubleshooting

### Common Issues

**1. "Ollama not found" or "Cannot connect to Ollama"**
```bash
# Install Ollama from https://ollama.com
# Start Ollama service
ollama serve

# Verify it's running
curl http://localhost:11434/api/tags

# Download the model
ollama pull llama3.2:1b
```

**2. "ModuleNotFoundError: No module named 'app'"**
```bash
# Make sure you're in the backend directory
cd backend

# Run with module syntax
python -m app.main

# NOT: python main.py
```

**3. "Port 8000 already in use"**
```bash
# Find what's using the port
# Windows:
netstat -ano | findstr :8000

# Mac/Linux:
lsof -i :8000

# Kill the process or change the port in app/main.py
```

**4. "Database not found" or "No data"**
```bash
cd backend

# Initialize database
python -m app.scripts.populate_vehicle_data

# Verify database exists
ls data/chatbot.db  # Should exist
```

**5. Frontend shows "Network Error"**
```bash
# Make sure backend is running
# Check: http://localhost:8000/docs

# If backend is on different port, update frontend:
# frontend/src/components/ChatInterface.tsx
# Change: http://localhost:8000 to your backend URL
```

**6. "Slow responses" or "Timeout"**
```bash
# Use faster model (less accurate but faster)
ollama pull llama3.2:1b

# Or reduce top_k in backend/app/api/chat.py:
# top_k: int = 3  # Lower = faster
```

**7. Python package installation fails**
```bash
# Use virtual environment (recommended)
python -m venv venv

# Activate:
# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate

# Then install:
pip install -r requirements.txt
```

**8. "sentence-transformers" download is slow**
```bash
# This is normal - first run downloads ~400MB of models
# It's cached after first run
# Be patient, it's a one-time download
```

---

## 📚 Documentation

- **API Documentation** - Available at `http://localhost:8000/docs` when running
- **Testing Documentation** - See test coverage reports in `backend/htmlcov/` and `frontend/coverage/`

---

## 🚀 Deployment

### For Production Deployment:

1. **Use a production WSGI server:**
   ```bash
   # Install gunicorn
   pip install gunicorn
   
   # Run backend with gunicorn
   gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
   ```

2. **Build frontend for production:**
   ```bash
   cd frontend
   npm run build
   # Deploy the 'dist' folder to a static hosting service
   ```

3. **Environment Variables:**
   - Set `OLLAMA_HOST` to your Ollama server URL
   - Configure `DATABASE_URL` for production database
   - Update CORS settings in `backend/app/main.py`

4. **Recommended Services:**
   - **Backend:** Railway, Render, DigitalOcean
   - **Frontend:** Vercel, Netlify, Cloudflare Pages
   - **Database:** PostgreSQL on managed service
   - **LLM:** Self-hosted Ollama or API service

---

## 🤝 Contributing

This is a demonstration project. For improvements:
1. Fork the repository
2. Create a feature branch
3. Add tests for new features
4. Submit a pull request

---

## 📄 License

MIT License - feel free to use this project for learning and demonstration.

---

## 🙏 Acknowledgments

- **Ollama** - Local LLM inference
- **Sentence-Transformers** - Text embeddings
- **FastAPI** - Modern Python web framework
- **React** - UI library

---

## 📞 Contact

For questions or feedback, please open an issue on GitHub.

---

**Built with ❤️ to demonstrate modern RAG architecture and best practices**

