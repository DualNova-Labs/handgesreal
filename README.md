# Gesture Talk Frontend

AI-powered real-time sign language recognition and translation system - React Frontend

## 🎯 Overview

Gesture Talk is a web application that enables seamless communication between hearing-impaired individuals and the general population through real-time sign language recognition and translation.

### Key Features

- **Real-time Gesture Recognition**: Live camera feed with AI-powered gesture detection
- **Text-to-Speech**: Convert recognized gestures to spoken audio
- **Gesture Library**: Browse and learn supported sign language gestures
- **Translation History**: Track and export all translations
- **AI Training Dashboard**: Monitor and train recognition models
- **User Dashboard**: Comprehensive analytics and system monitoring

## 🚀 Quick Start

### Prerequisites

- Node.js 18.x or higher
- npm or yarn
- Backend server running (see Backend Setup below)

### Installation

1. **Install dependencies:**
   ```bash
   npm install
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env.local
   ```

3. **Start development server:**
   ```bash
   npm run dev
   ```

4. **Access the application:**
   - Frontend: http://localhost:5173
   - API Docs: http://localhost:8000/api/docs (if backend is running)

## 📁 Project Structure

```
frontend/
├── src/
│   ├── components/       # Reusable UI components
│   │   ├── auth/         # Authentication components
│   │   ├── dashboard/    # Dashboard widgets
│   │   ├── layout/       # Layout components
│   │   └── ui/           # Base UI components
│   ├── contexts/         # React context providers
│   │   └── AuthContext.jsx
│   ├── hooks/            # Custom React hooks
│   │   └── useApi.js
│   ├── pages/            # Page components
│   │   ├── Dashboard.jsx
│   │   ├── LiveRecognition.jsx
│   │   ├── GestureLibrary.jsx
│   │   ├── TranslationHistory.jsx
│   │   ├── AITraining.jsx
│   │   └── ...
│   ├── services/         # API services
│   │   └── api.js
│   ├── lib/              # Utility functions
│   ├── assets/           # Static assets
│   ├── App.jsx           # Main app component
│   └── main.jsx          # Entry point
├── backend/              # Python FastAPI backend
├── public/               # Static files
├── index.html
├── package.json
├── vite.config.js
├── tailwind.config.js
└── README.md
```

## 🔧 Backend Integration

The frontend is designed to work with the Gesture Talk Python backend. 

### Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Create virtual environment:**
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

4. **Configure environment:**
   ```bash
   cp .env.example .env
   ```

5. **Start backend server:**
   ```bash
   python main.py
   ```

   The backend will be available at http://localhost:8000

### Running Both Services

For development, you'll need both the frontend and backend running:

**Terminal 1 - Backend:**
```bash
cd backend
venv\Scripts\activate  # Windows
python main.py
```

**Terminal 2 - Frontend:**
```bash
npm run dev
```

## 🔐 Authentication

The application uses JWT-based authentication. Default demo accounts:

| Email | Password | Role |
|-------|----------|------|
| demo@gesturetalk.com | demo123 | User |
| admin@gesturetalk.com | admin123 | Administrator |

## 📡 API Configuration

Configure the backend URL in `.env.local`:

```env
# Backend API URL
VITE_API_URL=http://localhost:8000/api

# WebSocket URL for real-time recognition
VITE_WS_URL=ws://localhost:8000/api
```

## 🎥 Real-time Recognition

The LiveRecognition page supports two modes:

1. **WebSocket Mode** (preferred): Real-time streaming via WebSocket connection
2. **REST API Mode** (fallback): Periodic frame submission via REST API

The application automatically falls back to REST mode if WebSocket connection fails.

## 📦 Available Scripts

```bash
# Development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Lint code
npm run lint
```

## 🛠️ Tech Stack

- **React 18** - UI framework
- **Vite** - Build tool
- **Tailwind CSS** - Styling
- **Framer Motion** - Animations
- **React Router** - Routing
- **Radix UI** - Accessible components
- **Lucide Icons** - Icon library

## 🎨 UI Components

The application uses a custom component library built on Radix UI primitives:

- `Button` - Various button styles
- `Card` - Content containers
- `Badge` - Status indicators
- `Input` - Form inputs
- `Dialog` - Modal dialogs
- `Tabs` - Tabbed interfaces
- `Toast` - Notifications

## 📱 Responsive Design

The application is fully responsive and works on:
- Desktop browsers
- Tablets
- Mobile devices (limited camera support)

## 🔒 Security

- JWT tokens stored in localStorage
- Automatic token refresh
- Protected routes with ProtectedRoute component
- CORS configured for development

## 🐛 Troubleshooting

### Camera not working
- Ensure browser has camera permissions
- Use HTTPS in production (required for camera access)
- Check if another application is using the camera

### Backend connection failed
- Verify backend is running on port 8000
- Check CORS configuration
- Verify API URL in environment variables

### WebSocket disconnecting
- Check network stability
- Application will automatically fall back to REST API

## 📄 License

This project is part of the Gesture Talk sign language recognition system.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request