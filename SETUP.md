# 🚀 Complete Setup Guide

This guide will walk you through setting up all components required for the RAG Chatbot SaaS system.

## 📋 Prerequisites

- **Python 3.8+**
- **Node.js 16+**
- **Git**
- **Internet connection** (for model downloads)

---

## 🦙 Ollama Setup (Local LLM)

### 1. Install Ollama

**Windows:**
```bash
# Download and run the installer
# Visit: https://ollama.ai/download/windows
# Or use PowerShell (Admin):
iwr -useb https://ollama.ai/install.ps1 | iex
```

**macOS:**
```bash
# Download and run the installer
# Visit: https://ollama.ai/download/mac
# Or use Homebrew:
brew install ollama
```

**Linux:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

### 2. Start Ollama Service

```bash
# Start Ollama server
ollama serve

# Verify it's running (should show API info)
curl http://localhost:11434/api/tags
```

### 3. Download LLM Model

```bash
# Download Mistral (recommended for this project)
ollama pull mistral

# Alternative models you can use:
ollama pull llama3      # Larger, more capable
ollama pull codellama   # Code-focused model
ollama pull phi          # Smaller, faster model

# List downloaded models
ollama list
```

### 4. Test Ollama

```bash
# Test chat with model
ollama run mistral

# Test via API
curl http://localhost:11434/api/generate \
  -d '{
    "model": "mistral",
    "prompt": "Hello, how are you?",
    "stream": false
  }'
```

---

## 🗄️ MongoDB Setup

### Option 1: Local Installation

**Windows:**
```bash
# Download MongoDB Community Server
# Visit: https://www.mongodb.com/try/download/community
# Install with default settings
# MongoDB will run as a service
```

**macOS:**
```bash
# Using Homebrew
brew tap mongodb/brew
brew install mongodb-community
brew services start mongodb/brew/mongodb-community
```

**Linux (Ubuntu/Debian):**
```bash
# Import public key
wget -qO - https://www.mongodb.org/static/pgp/server-7.0.asc | sudo apt-key add -

# Add repository
echo "deb [ arch=amd64,arm64 ] https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/7.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-7.0.list

# Install MongoDB
sudo apt-get update
sudo apt-get install -y mongodb-org

# Start and enable service
sudo systemctl start mongod
sudo systemctl enable mongod
```

### Option 2: Docker (Recommended for simplicity)

```bash
# Pull and run MongoDB
docker run --name mongodb -p 27017:27017 -d mongo:latest

# With data persistence (recommended)
docker run --name mongodb -p 27017:27017 -v mongodb_data:/data/db -d mongo:latest

# Start/stop existing container
docker start mongodb
docker stop mongodb
```

### Option 3: MongoDB Atlas (Cloud)

1. Go to https://www.mongodb.com/atlas
2. Create free account
3. Create free cluster (M0 tier)
4. Configure network access (allow your IP)
5. Get connection string
6. Update `.env` with Atlas connection string

---

## 🐍 Python Environment Setup

### 1. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate on Windows
venv\Scripts\activate

# Activate on macOS/Linux
source venv/bin/activate

# Verify activation (should show (venv) in prompt)
```

### 2. Install Python Dependencies

```bash
# Install requirements
pip install -r requirements.txt

# If pip install fails, upgrade pip first
pip install --upgrade pip

# Verify installation
pip list
```

### 3. Common Installation Issues

**FAISS Installation Issues:**
```bash
# If FAISS fails, try specific version
pip install faiss-cpu==1.7.4

# Or without CUDA (CPU only)
pip install faiss-cpu --no-cache-dir
```

**PDF Processing Issues:**
```bash
# If pdfplumber fails, try alternatives
pip install PyPDF2==3.0.1
```

---

## ⚛️ Node.js & Frontend Setup

### 1. Install Node.js

**Download from:** https://nodejs.org/ (v16 or higher recommended)

**Using Version Managers:**
```bash
# Windows (Chocolatey)
choco install nodejs

# macOS (Homebrew)
brew install node

# Linux (nvm)
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash
nvm install 18
nvm use 18
```

### 2. Install Frontend Dependencies

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# If npm install fails, try:
npm cache clean --force
npm install

# Verify installation
npm --version
node --version
```

### 3. Build Issues & Solutions

**Node Modules Issues:**
```bash
# Clear and reinstall
rm -rf node_modules package-lock.json
npm install

# Use different registry if needed
npm install --registry https://registry.npmjs.org/
```

---

## 🔧 Environment Configuration

### 1. Create Environment File

```bash
# Copy the template
cp .env.example .env

# Edit with your preferred editor
# Windows: notepad .env
# macOS/Linux: nano .env or vim .env
```

### 2. Configure .env File

```env
# === SECURITY (CHANGE IN PRODUCTION) ===
SECRET_KEY=your-super-secret-key-change-this-in-production-please
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# === DATABASE ===
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=rag_chatbot

# === LLM CONFIGURATION ===
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral

# === FILE UPLOAD ===
MAX_FILE_SIZE=10485760  # 10MB in bytes
ALLOWED_EXTENSIONS=.pdf,.txt
UPLOAD_DIR=uploads

# === VECTOR STORE ===
VECTOR_STORE_DIR=vector_store
EMBEDDING_MODEL=all-MiniLM-L6-v2

# === RAG SETTINGS ===
CHUNK_SIZE=400
CHUNK_OVERLAP=50
TOP_K_RETRIEVAL=5
MAX_CHAT_HISTORY=10

# === DEVELOPMENT ===
DEBUG=false
APP_NAME="RAG Chatbot SaaS"
APP_VERSION="1.0.0"
```

### 3. Environment-Specific Configurations

**Development (.env):**
```env
DEBUG=true
SECRET_KEY=dev-secret-key-not-for-production
```

**Production (.env.production):**
```env
DEBUG=false
SECRET_KEY=your-very-secure-production-secret-key
```

---

## 🚀 Complete Startup Sequence

### Step 1: Start Core Services

**Terminal 1 - MongoDB:**
```bash
# Local MongoDB
mongod

# OR Docker MongoDB
docker start mongodb

# Verify connection
mongo --eval "db.adminCommand('ismaster')"
```

**Terminal 2 - Ollama:**
```bash
# Start Ollama service
ollama serve

# Verify it's running
curl http://localhost:11434/api/tags

# If model not downloaded, download it
ollama pull mistral
```

### Step 2: Start Backend

**Terminal 3 - FastAPI:**
```bash
# Activate Python environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Start FastAPI server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Test API health
curl http://localhost:8000/health

# Access API docs
# Open http://localhost:8000/docs in browser
```

### Step 3: Start Frontend

**Terminal 4 - React:**
```bash
# Navigate to frontend
cd frontend

# Start development server
npm start

# Opens at http://localhost:3000
# If not opening automatically, visit the URL manually
```

---

## ✅ Verification Checklist

### Services Running:
- [ ] MongoDB on port 27017
- [ ] Ollama on port 11434
- [ ] FastAPI on port 8000
- [ ] React on port 3000

### Models & Data:
- [ ] Mistral model downloaded: `ollama list`
- [ ] Database connection working
- [ ] Vector store directory created

### API Endpoints:
- [ ] Health check: http://localhost:8000/health
- [ ] API docs: http://localhost:8000/docs
- [ ] Frontend: http://localhost:3000

### Test Flow:
1. [ ] Register new user
2. [ ] Login successfully
3. [ ] Upload a PDF document
4. [ ] Wait for processing
5. [ ] Start chat and ask questions
6. [ ] Verify responses come from documents

---

## 🐛 Troubleshooting Guide

### Ollama Issues

**Port 11434 blocked:**
```bash
# Check if port is in use
netstat -an | grep 11434  # Linux/macOS
netstat -ano | findstr 11434  # Windows

# Kill process using port
sudo kill -9 <PID>  # Linux/macOS
taskkill /PID <PID> /F  # Windows

# Or use different port in .env
OLLAMA_BASE_URL=http://localhost:11435
```

**Model download fails:**
```bash
# Check internet connection
curl -I https://ollama.ai

# Clear Ollama cache
rm -rf ~/.ollama
# Windows: rmdir /s %USERPROFILE%\.ollama

# Retry download
ollama pull mistral
```

### MongoDB Issues

**Connection refused:**
```bash
# Check if MongoDB is running
sudo systemctl status mongod  # Linux
brew services list | grep mongodb  # macOS

# Start MongoDB
sudo systemctl start mongod  # Linux
brew services start mongodb/brew/mongodb-community  # macOS

# Check MongoDB logs
sudo tail -f /var/log/mongodb/mongod.log  # Linux
```

**Permission denied:**
```bash
# Fix data directory permissions
sudo mkdir -p /data/db
sudo chown -R $USER /data/db  # Linux/macOS
# Windows: Run MongoDB as Administrator
```

### Python Issues

**FAISS installation fails:**
```bash
# Install CPU version
pip install faiss-cpu==1.7.4 --no-cache-dir

# If still fails, try conda
conda install -c conda-forge faiss-cpu
```

**Import errors:**
```bash
# Reinstall problematic packages
pip uninstall sentence-transformers
pip install sentence-transformers==2.2.2

# Clear Python cache
find . -name "*.pyc" -delete
find . -name "__pycache__" -type d -exec rm -rf {} +
```

### Frontend Issues

**npm install fails:**
```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and package-lock
rm -rf node_modules package-lock.json

# Reinstall
npm install

# Use legacy peer deps if needed
npm install --legacy-peer-deps
```

**Build fails:**
```bash
# Check Node.js version
node --version  # Should be 16+

# Update if needed
nvm install 18
nvm use 18

# Rebuild
npm run build
```

### General Issues

**Port conflicts:**
```bash
# Check what's using ports
netstat -tulpn | grep :8000  # Linux/macOS
netstat -ano | findstr :8000  # Windows

# Kill conflicting processes
sudo kill -9 <PID>  # Linux/macOS
taskkill /PID <PID> /F  # Windows
```

**Environment variables not loading:**
```bash
# Check .env file exists
ls -la .env

# Verify syntax
cat .env

# Test loading
python -c "from app.core.config import settings; print(settings.mongodb_url)"
```

---

## 🔄 Development Workflow

### Daily Development:
```bash
# 1. Start services
docker start mongodb
ollama serve

# 2. Activate environment
source venv/bin/activate

# 3. Start backend
python -m uvicorn app.main:app --reload

# 4. Start frontend (new terminal)
cd frontend && npm start
```

### Code Updates:
```bash
# Backend changes auto-reload with --reload flag

# Frontend changes auto-reload with npm start

# If models change, restart services
pkill -f uvicorn
python -m uvicorn app.main:app --reload
```

### Testing:
```bash
# Backend tests
pytest

# Frontend tests
cd frontend && npm test

# API testing
curl http://localhost:8000/api/auth/me -H "Authorization: Bearer <token>"
```

---

## 📚 Additional Resources

- **Ollama Documentation:** https://github.com/ollama/ollama
- **FastAPI Docs:** https://fastapi.tiangolo.com/
- **MongoDB Docs:** https://docs.mongodb.com/
- **React Docs:** https://react.dev/
- **Tailwind CSS:** https://tailwindcss.com/

---

## 🆘 Getting Help

If you encounter issues:

1. **Check logs** for error messages
2. **Verify all services** are running
3. **Ensure environment variables** are set correctly
4. **Check this guide** for common solutions
5. **Search GitHub issues** for specific errors
6. **Join community forums** for additional support

---

**🎉 Once everything is running, visit http://localhost:3000 to start using your RAG Chatbot!**
