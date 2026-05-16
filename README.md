# 🤖 RAG Chatbot

A production-ready Retrieval-Augmented Generation (RAG) chatbot system built with FastAPI and React. Upload documents and ask questions conversationally with accurate answers grounded in your content.

## ✨ Features

- 🔐 **Multi-user Authentication** - JWT-based secure login system
- 📄 **Document Processing** - Upload and process PDF/text files
- 🔍 **Vector Search** - FAISS-powered semantic search
- 💬 **Conversational AI** - Chat with memory and follow-up questions
- 🎯 **Context-Aware** - Answers strictly from document context
- 📊 **Real-time Streaming** - Live chat responses
- 📱 **Modern UI** - Responsive React frontend with Tailwind CSS

## 🏗️ Architecture

```
├── app/                    # FastAPI Backend
│   ├── core/              # Configuration & Database
│   ├── models/            # Pydantic Models
│   ├── routes/            # API Endpoints
│   ├── services/          # Business Logic
│   └── utils/             # Utilities
├── frontend/              # React Frontend
│   ├── src/
│   │   ├── components/    # React Components
│   │   ├── pages/         # Page Components
│   │   └── contexts/      # React Contexts
├── uploads/               # Uploaded Documents
├── vector_store/          # FAISS Indices
└── README.md
```

## 🛠️ Tech Stack

### Backend
- **FastAPI** - Async web framework
- **MongoDB** - Document database
- **FAISS** - Vector similarity search
- **sentence-transformers** - Text embeddings
- **Ollama** - Local LLM integration
- **JWT** - Authentication tokens

### Frontend
- **React** - UI framework
- **Tailwind CSS** - Styling
- **Axios** - HTTP client
- **React Router** - Navigation

## 🚀 Quick Start

### Prerequisites

1. **Python 3.8+**
2. **Node.js 16+**
3. **MongoDB**
4. **Ollama** (for local LLM)

### 1. Clone & Setup

```bash
git clone <repository-url>
cd rag-chatbot-saas
```

### 2. Backend Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment configuration
cp .env.example .env

# Edit .env with your configuration
# Make sure to change SECRET_KEY in production
```

### 3. Database Setup

```bash
# Start MongoDB (if not running)
mongod

# The app will auto-create indexes on startup
```

### 4. LLM Setup (Ollama)

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Download Mistral model
ollama pull mistral

# Start Ollama server
ollama serve
```

### 5. Start Backend

```bash
# Run the FastAPI server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### 6. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

The frontend will be available at `http://localhost:3000`

## 📖 API Documentation

### Authentication Endpoints

- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - User login
- `GET /api/auth/me` - Get current user
- `POST /api/auth/refresh` - Refresh token

### Document Endpoints

- `POST /api/documents/upload` - Upload document
- `GET /api/documents/` - List user documents
- `GET /api/documents/{id}` - Get document details
- `DELETE /api/documents/{id}` - Delete document
- `POST /api/documents/{id}/reprocess` - Reprocess document

### Chat Endpoints

- `POST /api/chat/` - Send message (non-streaming)
- `POST /api/chat/stream` - Send message (streaming)
- `GET /api/chat/sessions` - List chat sessions
- `GET /api/chat/sessions/{id}/history` - Get chat history
- `DELETE /api/chat/sessions/{id}` - Delete chat session

## 🧪 Sample API Requests

### Register User

```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "full_name": "John Doe",
    "password": "securepassword123"
  }'
```

### Login

```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword123"
  }'
```

### Upload Document

```bash
curl -X POST "http://localhost:8000/api/documents/upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@document.pdf"
```

### Send Chat Message

```bash
curl -X POST "http://localhost:8000/api/chat/" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is this document about?",
    "session_id": "optional-session-id"
  }'
```

## ⚙️ Configuration

### Environment Variables

Key configuration options in `.env`:

```env
# Security
SECRET_KEY=your-super-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Database
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=rag_chatbot

# LLM
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral

# RAG Settings
CHUNK_SIZE=400
TOP_K_RETRIEVAL=5
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

## 🔧 Development

### Running Tests

```bash
# Backend tests
pytest

# Frontend tests
cd frontend && npm test
```

### Code Formatting

```bash
# Backend
black app/
isort app/

# Frontend
cd frontend && npm run lint
```

## 📦 Production Deployment

### Backend Deployment

1. **Environment Setup**
   ```bash
   export SECRET_KEY="your-production-secret"
   export MONGODB_URL="mongodb://your-production-db"
   export DEBUG=false
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run with Gunicorn**
   ```bash
   gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
   ```

### Frontend Deployment

1. **Build for Production**
   ```bash
   cd frontend
   npm run build
   ```

2. **Serve Static Files**
   - Configure your web server to serve `frontend/build`
   - Update FastAPI static files path in `main.py`

## 🔒 Security Considerations

- Change `SECRET_KEY` in production
- Use HTTPS in production
- Implement rate limiting
- Validate file uploads thoroughly
- Sanitize user inputs
- Use environment variables for sensitive data

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Troubleshooting

### Common Issues

1. **Ollama Connection Failed**
   - Ensure Ollama is running: `ollama serve`
   - Check if model is installed: `ollama list`

2. **MongoDB Connection Error**
   - Verify MongoDB is running
   - Check connection string in `.env`

3. **Embedding Model Download Fails**
   - Check internet connection
   - Model will download on first use (may take time)

4. **Frontend Build Fails**
   - Clear node_modules: `rm -rf node_modules && npm install`
   - Check Node.js version compatibility

### Getting Help

- Check the logs for detailed error messages
- Verify all environment variables are set correctly
- Ensure all services are running before starting the app

## 🚀 Future Enhancements

- [ ] Support for more document formats (DOCX, PPTX)
- [ ] Advanced chunking strategies
- [ ] Multiple LLM provider support
- [ ] Document versioning
- [ ] Advanced search filters
- [ ] Analytics and usage metrics
- [ ] Team collaboration features
- [ ] API rate limiting
- [ ] Document OCR for image-based PDFs
- [ ] Real-time collaboration

---

**Built with ❤️ for the AI community**
