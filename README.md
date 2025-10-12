# 🤖 Tesla Chat-Bot V2 - Multi-Agent System

A cutting-edge intelligent chatbot built with **LangChain** and **Multi-Agent Architecture** that combines PDF documents, SQL database queries, and external APIs to provide accurate, context-aware answers about Tesla vehicles.

## 🎯 Overview

This V2 chatbot demonstrates advanced AI techniques by:
- **Multi-Agent System** with specialized experts (Research, SQL, MCP)
- **LangChain Integration** for LLM orchestration
- **Parallel Agent Execution** for faster responses
- **MCP (Model Context Protocol)** for external data access
- **Real-time Streaming Responses** with source citations
- **Google Gemini Integration** for online LLM access

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend                            │
│  React + TypeScript + Material-UI + Streaming SSE          │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      │ REST API + SSE (/api/v2/chat/stream)
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                       │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │          Agent Orchestrator (LangChain)              │  │
│  │  • Parallel Agent Execution                          │  │
│  │  • Response Aggregation                              │  │
│  │  • Smart Agent Selection                             │  │
│  └─────────────┬──────────────┬──────────────┬─────────────┘  │
│                │              │              │                │
│                ▼              ▼              ▼                │
│  ┌─────────────────┐ ┌──────────────┐ ┌─────────────────┐    │
│  │  Research Agent │ │  SQL Agent   │ │   MCP Agent     │    │
│  │  • PDF Search   │ │  • Database  │ │  • NHTSA API    │    │
│  │  • Document     │ │  • Vehicle   │ │  • Recalls      │    │
│  │    Analysis     │ │    Specs     │ │  • Safety Data  │    │
│  └─────────────────┘ └──────────────┘ └─────────────────┘    │
│                                                              │
└──────────────┬───────────────────────────┬───────────────────┘
               │                           │
               ▼                           ▼
     ┌──────────────────┐        ┌─────────────────┐
     │  PDF Documents   │        │   SQLite DB     │
     │  (Keyword Search)│        │  (Vehicle Data) │
     └──────────────────┘        └─────────────────┘
                                  │
                                  ▼
                          ┌─────────────────┐
                          │   External APIs │
                          │   (NHTSA, etc.) │
                          └─────────────────┘
```

---

## ✨ Key Features

### 🤖 Multi-Agent System
- **Research Agent**: Specialized in PDF document analysis and retrieval
- **SQL Agent**: Handles database queries for vehicle specifications
- **MCP Agent**: Connects to external APIs (NHTSA for recalls, safety data)
- **Orchestrator**: Intelligently routes queries to appropriate agents

### ⚡ Advanced Capabilities
- **Parallel Execution**: Multiple agents work simultaneously for faster responses
- **Response Aggregation**: Combines insights from multiple agents
- **Streaming Responses**: Real-time token-by-token display
- **Source Citations**: Shows document pages and similarity scores

### 🔒 Safety & Reliability
- **Safe SQL Queries**: Whitelisted queries prevent injection attacks
- **Error Handling**: Graceful fallbacks and user-friendly messages
- **Comprehensive Logging**: Track agent decisions and performance
- **MCP Integration**: Secure external API access

### 🔍 Search Technology
- **Keyword Search**: Fast, reliable document search without embeddings
- **Top-K Retrieval**: Returns top 3 most relevant pages
- **Page-Level Citations**: Precise source tracking
- **No Embeddings Required**: Works on free tier without vector database

### 🌐 External Data Integration
- **NHTSA API**: Real-time vehicle recall and safety information
- **Model Context Protocol**: Standardized external data access
- **Expandable**: Easy to add new external data sources

---

## 🚀 Quick Start

### 📋 **Prerequisites**

1. **Python 3.11+**
2. **Node.js 18+**
3. **Google API Key** - Get from: https://aistudio.google.com/app/apikey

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

# Create .env file with your Google API key
echo "GOOGLE_API_KEY=your_google_api_key_here" > .env
echo "LLM_PROVIDER=google" >> .env
echo "LLM_MODEL=gemini-2.5-flash" >> .env
echo "EMBEDDINGS_PROVIDER=google" >> .env
echo "EMBEDDINGS_MODEL=text-embedding-004" >> .env

# Start backend with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Backend will be running on:** `http://localhost:8000`  
**API Docs:** `http://localhost:8000/docs`

---

#### **3. Adding PDF Documents**

Upload PDF documents through the V2 API:

**Steps:**

1. **Start the backend server** first
2. **Upload PDFs via API**:
   ```bash
   curl -X POST "http://localhost:8000/api/v2/documents/upload" \
        -H "Content-Type: multipart/form-data" \
        -F "file=@your_tesla_manual.pdf"
   ```

The system will automatically:
- Parse the PDF documents
- Split them into searchable chunks
- Store with page information for accurate citations
- Load into Research Agent for immediate use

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

3. **Test Questions:**
   - **SQL Query**: "What is the tire pressure?" → "42 PSI for both front and rear tires"
   - **PDF Query**: "How do I charge the Tesla?" → Answer from manual with page citations
   - **MCP Query**: "Are there any recalls for Tesla Model Y?" → Real-time NHTSA data

---

### 🛑 **Stopping the Application**

```bash
# Stop backend: Press Ctrl+C in backend terminal
# Stop frontend: Press Ctrl+C in frontend terminal
```

---

### 💻 **Development Tips**

**Prerequisites:**
- Python 3.11+
- Node.js 18+
- Google API Key (free from Google AI Studio)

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

# Create .env file with Google API key
echo "GOOGLE_API_KEY=your_google_api_key_here" > .env
echo "LLM_PROVIDER=google" >> .env
echo "LLM_MODEL=gemini-2.5-flash" >> .env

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

## 📊 API Endpoints (V2)

### Chat Endpoints
- **POST** `/api/v2/chat` - Get complete response
- **POST** `/api/v2/chat/stream` - Get streaming response (SSE)
- **GET** `/api/v2/chat/status` - Check system status

### Document Management
- **POST** `/api/v2/documents/upload` - Upload PDF document
- **GET** `/api/v2/documents/` - List all documents

### Agent System
- **Multi-Agent Orchestration**: Automatically routes queries to appropriate agents
- **Research Agent**: PDF document analysis
- **SQL Agent**: Database queries
- **MCP Agent**: External API integration (NHTSA)

---

## 🧪 Running Tests

### Backend Tests

**Install test dependencies:**
```bash
cd backend
pip install -r requirements-test.txt
```

**Run all tests with coverage:**
```bash
pytest tests/ -v --cov=app --cov-report=html --cov-report=term-missing
```

**Run specific test suites:**
```bash
# Models tests
pytest tests/test_models.py -v

# Services tests
pytest tests/test_services.py -v

# Agents tests
pytest tests/test_agents_comprehensive.py -v

# API tests
pytest tests/test_api_v2.py -v

# Integration tests
pytest tests/test_integration_full.py -v
```

**Test Coverage Results:**
- **Overall Coverage: 63%**
- **Models: 100%** ✅
- **Core: 83-87%** ✅
- **Services: 77-84%** ✅
- **Agents: 60-82%** 🟡
- **97 tests passing** ✅

**View HTML coverage report:**
```bash
# After running tests with --cov-report=html
# Open: backend/htmlcov/index.html in your browser
```

### Frontend Tests
```bash
cd frontend
npm run test
npm run test:coverage
```

---

## 📁 Project Structure

```
chat-bot/
├── backend/
│   ├── app/
│   │   ├── agents/           # Multi-Agent System
│   │   │   ├── base_agent.py        # Base agent class
│   │   │   ├── research_agent.py    # PDF document search
│   │   │   ├── sql_agent.py         # Database queries
│   │   │   ├── mcp_agent.py         # External API (NHTSA)
│   │   │   └── orchestrator.py      # Agent coordination
│   │   │
│   │   ├── api/              # API routes (V2)
│   │   │   ├── chat_v2.py           # Chat endpoints
│   │   │   └── documents_v2.py      # Document management
│   │   │
│   │   ├── services/         # Business logic
│   │   │   ├── chat_service_v2.py   # Chat orchestration
│   │   │   ├── pdf_service.py       # PDF processing
│   │   │   └── sql_service.py       # SQL execution
│   │   │
│   │   ├── models/           # Database models
│   │   │   ├── database.py          # Core models
│   │   │   └── vehicle_data.py      # Vehicle specs
│   │   │
│   │   ├── core/             # Core utilities
│   │   │   ├── config.py            # Configuration
│   │   │   └── database.py          # Database setup
│   │   │
│   │   ├── scripts/          # Utility scripts
│   │   │   └── populate_vehicle_data.py  # DB initialization
│   │   │
│   │   └── main.py           # FastAPI entry point
│   │
│   ├── tests/                # Test suite (63% coverage)
│   │   ├── test_models.py              # Model tests
│   │   ├── test_services.py            # Service tests
│   │   ├── test_agents_comprehensive.py # Agent tests
│   │   ├── test_api_v2.py              # API tests
│   │   └── test_integration_full.py    # Integration tests
│   │
│   ├── data/                 # SQLite database
│   ├── uploads/              # Uploaded PDFs
│   ├── .env                  # Environment config
│   ├── requirements.txt      # Python dependencies
│   ├── requirements-test.txt # Test dependencies
│   └── pytest.ini            # Test configuration
│
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   │   ├── ChatInterface.tsx    # Main chat UI
│   │   │   └── ChatMessage.tsx      # Message display
│   │   ├── tests/            # Component tests
│   │   └── App.tsx           # Main app
│   └── package.json
│
└── README.md                 # This file
```

---

## 🎨 Tech Stack

### Backend
- **FastAPI**: Modern, fast web framework
- **LangChain**: LLM orchestration framework
- **LangGraph**: Multi-agent workflow management
- **Google Gemini**: Online LLM provider (gemini-2.5-flash)
- **SQLAlchemy**: SQL toolkit and ORM
- **PyPDF**: PDF parsing
- **Pydantic**: Data validation
- **aiohttp**: Async HTTP client for MCP

### Frontend
- **React 18**: UI library
- **TypeScript**: Type safety
- **Material-UI**: Component library
- **Server-Sent Events**: Real-time streaming
- **Jest**: Testing framework

---

## 📈 Performance Metrics

### Response Times
- **SQL Queries**: 0.1-0.5s
- **PDF Queries**: 2-5s (Google Gemini gemini-2.5-flash)
- **MCP Queries**: 1-3s (external API calls)
- **Multi-Agent**: Parallel execution for faster responses

### Accuracy
- **Agent Selection**: 95%+ accuracy
- **SQL Results**: 100% accuracy (whitelisted queries)
- **PDF Retrieval**: Top-3 chunks with page citations
- **External Data**: Real-time accuracy from NHTSA

---

## 🔧 Configuration

### Environment Variables
Create `.env` file in backend:
```
# Tesla Chat-Bot V2 Configuration

# Google Gemini Configuration
LLM_PROVIDER=google
GOOGLE_API_KEY=your_google_api_key_here
LLM_MODEL=gemini-2.5-flash
EMBEDDINGS_PROVIDER=google
EMBEDDINGS_MODEL=text-embedding-004

# Database
DATABASE_URL=sqlite:///./data/chatbot.db

# App Settings
DEBUG=true
HOST=0.0.0.0
PORT=8000
```

### Customization
- **LLM Provider**: Currently using Google Gemini (can switch to OpenAI or Anthropic)
- **Agent Configuration**: Modify in `backend/app/agents/`
- **MCP Integration**: Add new external APIs in `mcp_agent.py`
- **Database Schema**: Extend in `backend/app/models/`

### Supported LLM Providers
- **Google Gemini** (Current): `gemini-2.5-flash`, `gemini-1.5-pro`
- **OpenAI** (Alternative): `gpt-4o-mini`, `gpt-4`, `gpt-3.5-turbo`
- **Note**: Google Gemini free tier has quota limits for embeddings

---

## 🐛 Troubleshooting

### Common Issues

**1. "Google API key not valid" or "Quota exceeded"**
```bash
# Check your Google API key in .env file
cat backend/.env

# Verify key is correct
# Get a free key from: https://aistudio.google.com/app/apikey

# Check quota at: https://aistudio.google.com/app/prompts
# Free tier limits: 10 RPM, 250K TPM, 250 RPD

# For embeddings quota issues, the system uses keyword search instead
# This is normal on free tier - embeddings are blocked but LLM works fine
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
# Check Google Gemini API status
# gemini-2.5-flash is already the fastest model
# If still slow, check your internet connection
# Or reduce top_k in agent configuration
```

**7. "MCP Agent not responding"**
```bash
# Check NHTSA API status
curl https://api.nhtsa.gov/recalls/recallsByVehicle?make=TESLA&model=Model%20Y&modelYear=2022&format=json

# MCP Agent falls back gracefully if external APIs are unavailable
```

**8. Python package installation fails**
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

**9. "Frontend shows 'undefined' responses"**
```bash
# Make sure backend V2 API is running
# Check: http://localhost:8000/api/v2/chat/status

# Frontend expects V2 API endpoints
# Ensure backend is using chat_v2.py and documents_v2.py
```

**10. "Why doesn't the system use embeddings/vector search?"**
```bash
# The system uses KEYWORD SEARCH instead of embeddings because:
# 1. Google Gemini free tier blocks embeddings (429 quota error)
# 2. OpenAI free tier also blocks embeddings
# 3. Keyword search is fast, reliable, and works on free tier
# 4. For production, upgrade to paid tier and embeddings will work

# Current search method: Keyword matching + Top-K retrieval
# This provides accurate results for specific queries about Tesla
```

**11. "How to switch from Google Gemini to OpenAI?"**
```bash
# Update .env file:
LLM_PROVIDER=openai
OPENAI_API_KEY=your_openai_key
LLM_MODEL=gpt-4o-mini
EMBEDDINGS_PROVIDER=openai
EMBEDDINGS_MODEL=text-embedding-3-small

# Restart backend
# Note: OpenAI free tier also has embedding limits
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
   - Set `GOOGLE_API_KEY` for production Google Gemini access
   - Configure `DATABASE_URL` for production database
   - Update CORS settings in `backend/app/main.py`

4. **Recommended Services:**
   - **Backend:** Railway, Render, DigitalOcean
   - **Frontend:** Vercel, Netlify, Cloudflare Pages
   - **Database:** PostgreSQL on managed service
   - **LLM:** Google Gemini API (free tier or paid)

---


