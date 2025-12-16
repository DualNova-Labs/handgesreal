# Gesture Talk Backend

AI-powered real-time sign language recognition and translation system backend.

## 🎯 Overview

Gesture Talk is a comprehensive backend API that provides:
- **Real-time Gesture Recognition**: Detect and classify sign language gestures using deep learning
- **Text-to-Speech**: Convert recognized gestures to spoken audio
- **Gesture Library**: Browse and manage supported sign language gestures
- **Translation History**: Track and export all translations
- **AI Training**: Train and improve recognition models with custom datasets
- **User Management**: Authentication, profiles, and preferences

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- Virtual environment (recommended)
- Docker & Docker Compose (optional, for containerized deployment)

### Installation

#### Option 1: Using Startup Scripts (Recommended)

**Windows:**
```bash
cd frontend/backend
scripts\start.bat init    # Initialize database and setup
scripts\start.bat dev     # Start development server
```

**Linux/Mac:**
```bash
cd frontend/backend
chmod +x scripts/start.sh
./scripts/start.sh init   # Initialize database and setup
./scripts/start.sh dev    # Start development server
```

#### Option 2: Manual Setup

1. **Clone and navigate to the backend directory:**
   ```bash
   cd frontend/backend
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Run database migrations:**
   ```bash
   alembic upgrade head
   ```

6. **Run the server:**
   ```bash
   python main.py
   ```

   Or using uvicorn directly:
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

7. **Access the API:**
   - API: http://localhost:8000
   - Swagger Docs: http://localhost:8000/api/docs
   - ReDoc: http://localhost:8000/api/redoc

#### Option 3: Docker Compose (Production)

```bash
cd frontend/backend

# Start all services (backend, PostgreSQL, Redis)
docker-compose up -d

# Start with development tools (includes pgAdmin)
docker-compose --profile dev up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down

# Stop and remove volumes (clean slate)
docker-compose down -v
```

**Docker Services:**
| Service | Port | Description |
|---------|------|-------------|
| backend | 8000 | FastAPI application |
| db | 5432 | PostgreSQL database |
| redis | 6379 | Redis cache (optional) |
| pgadmin | 5050 | Database admin UI (dev profile) |

## 📁 Project Structure

```
backend/
├── app/
│   ├── api/
│   │   └── routes/          # API endpoints
│   │       ├── auth.py      # Authentication routes
│   │       ├── users.py     # User management
│   │       ├── gestures.py  # Gesture library
│   │       ├── recognition.py # Real-time recognition + WebSocket
│   │       ├── translations.py # Translation history
│   │       ├── models.py    # ML model management
│   │       ├── training.py  # Model training
│   │       └── stats.py     # Dashboard statistics
│   ├── core/
│   │   ├── config.py        # Application settings
│   │   ├── database.py      # Database configuration
│   │   └── security.py      # Authentication & JWT
│   ├── models/              # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── gesture.py
│   │   ├── translation.py
│   │   ├── model.py
│   │   └── dataset.py
│   ├── schemas/             # Pydantic validation schemas
│   │   ├── user.py
│   │   ├── auth.py
│   │   ├── gesture.py
│   │   ├── recognition.py
│   │   ├── translation.py
│   │   ├── model.py
│   │   ├── training.py
│   │   └── stats.py
│   └── services/            # Business logic services
│       ├── model_service.py     # ML model inference
│       ├── tts_service.py       # Text-to-speech
│       ├── gesture_service.py   # Gesture operations
│       ├── recognition_service.py # Recognition logic
│       ├── training_service.py  # Training job management
│       ├── translation_service.py # Translation operations
│       └── user_service.py      # User operations
├── alembic/                 # Database migrations
│   ├── versions/            # Migration scripts
│   ├── env.py               # Migration environment
│   └── script.py.mako       # Migration template
├── ml_models/               # Trained ML model files
├── scripts/                 # Utility scripts
│   ├── start.sh             # Linux/Mac startup script
│   └── start.bat            # Windows startup script
├── static/
│   ├── uploads/             # User uploads
│   └── audio/               # Generated TTS audio
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
├── alembic.ini              # Alembic configuration
├── Dockerfile               # Container build file
├── docker-compose.yml       # Multi-container setup
├── .env.example             # Environment template
└── README.md
```

## 🗄️ Database Migrations

The project uses Alembic for database schema migrations with async SQLAlchemy support.

### Common Migration Commands

```bash
# Create a new migration (auto-generate from model changes)
alembic revision --autogenerate -m "Description of changes"

# Apply all pending migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Rollback all migrations
alembic downgrade base

# View current migration status
alembic current

# View migration history
alembic history --verbose
```

### Initial Setup

```bash
# Generate initial migration
alembic revision --autogenerate -m "Initial migration"

# Apply migration
alembic upgrade head

# Seed database with default data
python -c "import asyncio; from app.core.database import init_db; asyncio.run(init_db())"
```

## 🔌 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login` | User login |
| POST | `/api/auth/signup` | User registration |
| POST | `/api/auth/refresh` | Refresh access token |
| POST | `/api/auth/logout` | User logout |
| GET | `/api/auth/me` | Get current user |
| POST | `/api/auth/verify-token` | Verify token validity |
| POST | `/api/auth/change-password` | Change password |

### Users
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/users/me` | Get user profile |
| PUT | `/api/users/me` | Update profile |
| PUT | `/api/users/me/preferences` | Update preferences |
| GET | `/api/users/` | List users (admin) |

### Gestures
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/gestures/` | List all gestures |
| GET | `/api/gestures/library` | Get library format |
| GET | `/api/gestures/categories` | List categories |
| GET | `/api/gestures/{id}` | Get gesture by ID |
| GET | `/api/gestures/stats` | Get gesture statistics |
| POST | `/api/gestures/` | Create gesture (admin) |
| PUT | `/api/gestures/{id}` | Update gesture (admin) |
| DELETE | `/api/gestures/{id}` | Delete gesture (admin) |
| POST | `/api/gestures/search` | Search gestures |

### Recognition
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/recognition/recognize` | Recognize gesture from frame |
| POST | `/api/recognition/recognize/batch` | Batch recognition |
| POST | `/api/recognition/recognize/image` | Recognize from uploaded image |
| GET | `/api/recognition/config` | Get recognition configuration |
| WS | `/api/recognition/ws/{session_id}` | Real-time WebSocket recognition |
| POST | `/api/recognition/session/start` | Start recognition session |
| POST | `/api/recognition/session/{id}/end` | End session |
| GET | `/api/recognition/sessions/active` | List active sessions |
| GET | `/api/recognition/demo/gestures` | Get demo gestures |

### Translations
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/translations/` | List translation history |
| GET | `/api/translations/history` | Get formatted history |
| GET | `/api/translations/stats` | Get translation statistics |
| GET | `/api/translations/{id}` | Get translation by ID |
| POST | `/api/translations/` | Create translation |
| DELETE | `/api/translations/{id}` | Delete translation |
| DELETE | `/api/translations/bulk` | Delete multiple translations |
| POST | `/api/translations/export` | Export translations |
| POST | `/api/translations/search` | Search translations |

### Models
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/models/` | List ML models |
| GET | `/api/models/list` | Get model list items |
| GET | `/api/models/default` | Get default model |
| GET | `/api/models/{id}` | Get model by ID |
| GET | `/api/models/{id}/metrics` | Get model metrics |
| POST | `/api/models/{id}/deploy` | Deploy model |
| POST | `/api/models/{id}/evaluate` | Evaluate model |
| POST | `/api/models/compare` | Compare multiple models |
| POST | `/api/models/upload` | Upload new model |
| DELETE | `/api/models/{id}` | Delete model |

### Training
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/training/start` | Start training job |
| POST | `/api/training/stop` | Stop training |
| POST | `/api/training/jobs/{id}/pause` | Pause training |
| POST | `/api/training/jobs/{id}/resume` | Resume training |
| GET | `/api/training/jobs` | List training jobs |
| GET | `/api/training/jobs/{id}` | Get job details |
| GET | `/api/training/jobs/{id}/progress` | Get training progress |
| GET | `/api/training/jobs/{id}/metrics` | Get training metrics |
| DELETE | `/api/training/jobs/{id}` | Delete training job |
| GET | `/api/training/status` | Get training status |
| GET | `/api/training/datasets` | List datasets |
| GET | `/api/training/datasets/{id}` | Get dataset details |
| POST | `/api/training/datasets` | Create dataset |
| POST | `/api/training/datasets/{id}/samples` | Upload samples |
| DELETE | `/api/training/datasets/{id}` | Delete dataset |

### Statistics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stats/dashboard` | Dashboard statistics |
| GET | `/api/stats/system` | System status |
| GET | `/api/stats/activity` | Recent activity |
| GET | `/api/stats/analytics/summary` | Analytics summary |
| GET | `/api/stats/analytics/user` | User analytics |
| GET | `/api/stats/overview` | Stats overview |
| GET | `/api/stats/health` | Health check |

## 🔐 Authentication

The API uses JWT (JSON Web Tokens) for authentication.

### Getting a Token

```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "demo@gesturetalk.com", "password": "demo123"}'
```

### Using the Token

```bash
curl -X GET "http://localhost:8000/api/users/me" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Refreshing a Token

```bash
curl -X POST "http://localhost:8000/api/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "YOUR_REFRESH_TOKEN"}'
```

### Default Demo Users

| Email | Password | Role |
|-------|----------|------|
| demo@gesturetalk.com | demo123 | User |
| admin@gesturetalk.com | admin123 | Administrator |

## 🎥 Real-time Recognition (WebSocket)

Connect to the WebSocket endpoint for real-time gesture recognition:

```javascript
const sessionId = 'unique-session-id';
const token = 'your-jwt-token';
const ws = new WebSocket(`ws://localhost:8000/api/recognition/ws/${sessionId}?token=${token}`);

ws.onopen = () => {
  console.log('Connected to recognition service');
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  switch (data.type) {
    case 'connected':
      console.log('Session started:', data.payload.session_id);
      break;
    case 'recognition':
      console.log('Recognized:', data.payload.gesture);
      console.log('Confidence:', data.payload.confidence);
      console.log('Text:', data.payload.text);
      break;
    case 'error':
      console.error('Error:', data.payload.message);
      break;
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('Disconnected from recognition service');
};

// Send a frame for recognition
function sendFrame(base64ImageData) {
  ws.send(JSON.stringify({
    type: 'frame',
    payload: {
      image_data: base64ImageData,
      timestamp: Date.now()
    }
  }));
}

// End the session
function endSession() {
  ws.send(JSON.stringify({
    type: 'end_session'
  }));
  ws.close();
}
```

## 🤖 ML Model Integration

### Supported Model Formats

- TensorFlow/Keras (.h5, .keras)
- TensorFlow SavedModel
- PyTorch (.pt, .pth)
- ONNX (.onnx)

### Model Input Format

The recognition model expects normalized hand landmarks:
- 21 hand landmark points (MediaPipe format)
- Each point has x, y, z coordinates
- Input shape: (1, 63) - flattened [21 * 3]

### Adding Custom Models

1. Train your model with the expected input format
2. Save the model to `ml_models/` directory
3. Register via API:
   ```bash
   curl -X POST "http://localhost:8000/api/models/upload" \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -F "file=@your_model.h5" \
     -F "name=My Custom Model" \
     -F "model_type=CNN"
   ```
4. Deploy as default model:
   ```bash
   curl -X POST "http://localhost:8000/api/models/{model_id}/deploy" \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"set_as_default": true}'
   ```

## 🗄️ Database Configuration

### Default: SQLite (Development)

```env
DATABASE_URL=sqlite+aiosqlite:///./gesture_talk.db
```

### PostgreSQL (Production)

```env
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/gesture_talk
```

### Docker PostgreSQL

When using Docker Compose, the database is automatically configured:
```env
DATABASE_URL=postgresql+asyncpg://gesture_talk:gesture_talk_password@db:5432/gesture_talk_db
```

## 🔧 Configuration

All configuration is managed through environment variables. Key settings:

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | Gesture Talk API | Application name |
| `APP_VERSION` | 1.0.0 | Application version |
| `DEBUG` | true | Enable debug mode |
| `HOST` | 0.0.0.0 | Server host |
| `PORT` | 8000 | Server port |
| `SECRET_KEY` | (required) | JWT signing key |
| `DATABASE_URL` | SQLite | Database connection string |
| `CORS_ORIGINS` | localhost | Allowed CORS origins (JSON array) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 30 | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | 7 | Refresh token lifetime |
| `CONFIDENCE_THRESHOLD` | 0.7 | Minimum recognition confidence |
| `TTS_LANGUAGE` | en | Text-to-speech language |
| `LOG_LEVEL` | INFO | Logging level |

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_auth.py -v

# Run with verbose output
pytest -v --tb=short
```

## 📦 Deployment

### Using Startup Scripts

**Development:**
```bash
./scripts/start.sh dev    # Linux/Mac
scripts\start.bat dev     # Windows
```

**Production:**
```bash
./scripts/start.sh prod   # Linux/Mac
scripts\start.bat prod    # Windows
```

### Using Docker

**Build and run:**
```bash
docker build -t gesture-talk-backend .
docker run -p 8000:8000 -e SECRET_KEY=your-secret-key gesture-talk-backend
```

**Using Docker Compose (recommended for production):**
```bash
# Create .env file with production settings
cp .env.example .env
# Edit .env and set SECRET_KEY and other production values

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Scale backend workers
docker-compose up -d --scale backend=3
```

### Production Checklist

- [ ] Change `SECRET_KEY` to a secure random value (32+ characters)
- [ ] Set `DEBUG=false`
- [ ] Use PostgreSQL instead of SQLite
- [ ] Configure proper CORS origins
- [ ] Set up HTTPS/TLS (use a reverse proxy like nginx)
- [ ] Configure rate limiting
- [ ] Set up logging and monitoring
- [ ] Configure backup strategy for database
- [ ] Set up health check monitoring
- [ ] Review and restrict API access as needed

### Environment Variables for Production

```bash
# Generate a secure secret key
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

```env
# Production .env example
APP_NAME=Gesture Talk API
APP_VERSION=1.0.0
DEBUG=false
HOST=0.0.0.0
PORT=8000

# IMPORTANT: Change this to a secure random value!
SECRET_KEY=your-super-secure-random-key-here

# Database
DATABASE_URL=postgresql+asyncpg://user:password@db-host:5432/gesture_talk

# CORS - Set to your frontend domain(s)
CORS_ORIGINS=["https://your-frontend-domain.com"]

# Logging
LOG_LEVEL=WARNING
```

## 🤝 Frontend Integration

The backend is designed to work with the Gesture Talk React frontend. Update the frontend environment:

```env
# frontend/.env
VITE_API_BASE_URL=http://localhost:8000/api
VITE_WS_BASE_URL=ws://localhost:8000/api
```

For production:
```env
VITE_API_BASE_URL=https://api.your-domain.com/api
VITE_WS_BASE_URL=wss://api.your-domain.com/api
```

## 🛠️ Development Tools

### Code Formatting

```bash
# Format code with Black
black app/

# Sort imports with isort
isort app/

# Lint with flake8
flake8 app/

# Type checking with mypy
mypy app/
```

### Database Management

```bash
# Access PostgreSQL in Docker
docker-compose exec db psql -U gesture_talk -d gesture_talk_db

# pgAdmin (if using dev profile)
# Open http://localhost:5050
# Login: admin@gesturetalk.com / admin123
```

## 📊 Monitoring

### Health Check

```bash
curl http://localhost:8000/health
```

### API Documentation

- Swagger UI: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc
- OpenAPI JSON: http://localhost:8000/api/openapi.json

## 📄 License

This project is part of the Gesture Talk sign language recognition system.

## 🆘 Support

For issues and feature requests, please open an issue in the repository.

---

**Built with ❤️ for accessibility and inclusion**