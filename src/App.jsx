import React from "react";
import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import Layout from "@/components/layout/Layout";
import Landing from "@/pages/Landing";
import Login from "@/pages/Login";
import Signup from "@/pages/Signup";
import Dashboard from "@/pages/Dashboard";
import LiveRecognition from "@/pages/LiveRecognition";
import AirDrawing from "@/pages/AirDrawing";
import GestureLibrary from "@/pages/GestureLibrary";
import DemoTest from "@/pages/DemoTest";
import AITraining from "@/pages/AITraining";
import TranslationHistory from "@/pages/TranslationHistory";
import Profile from "@/pages/Profile";
import ProtectedRoute from "@/components/auth/ProtectedRoute";
import { AuthProvider } from "@/contexts/AuthContext";

/**
 * Main App component
 * Sets up routing and provides the main layout structure
 */
function App() {
  return (
    <AuthProvider>
      <Router>
        <Routes>
          {/* Public Routes - No Authentication Required */}
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />

          {/* Protected App Routes with Layout */}
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <Layout>
                  <Dashboard />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/live"
            element={
              <ProtectedRoute>
                <Layout>
                  <LiveRecognition />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/air-drawing"
            element={
              <ProtectedRoute>
                <Layout>
                  <AirDrawing />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/library"
            element={
              <ProtectedRoute>
                <Layout>
                  <GestureLibrary />
                </Layout>
              </ProtectedRoute>
            }
          />

          {/* Core App Pages */}
          <Route
            path="/demo"
            element={
              <ProtectedRoute>
                <Layout>
                  <DemoTest />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/training"
            element={
              <ProtectedRoute>
                <Layout>
                  <AITraining />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/history"
            element={
              <ProtectedRoute>
                <Layout>
                  <TranslationHistory />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <Layout>
                  <Profile />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/analytics"
            element={
              <ProtectedRoute>
                <Layout>
                  <PlaceholderPage title="Analytics" />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/community"
            element={
              <ProtectedRoute>
                <Layout>
                  <PlaceholderPage title="Community" />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/voice"
            element={
              <ProtectedRoute>
                <Layout>
                  <PlaceholderPage title="Voice Synthesis" />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/settings"
            element={
              <ProtectedRoute>
                <Layout>
                  <PlaceholderPage title="Settings" />
                </Layout>
              </ProtectedRoute>
            }
          />

          {/* 404 Route */}
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </Router>
    </AuthProvider>
  );
}

/**
 * Placeholder component for pages that haven't been implemented yet
 * @param {Object} props - Component props
 * @param {string} props.title - Page title to display
 */
const PlaceholderPage = ({ title }) => {
  return (
    <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
      <div className="w-16 h-16 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center mb-4">
        <span className="text-white font-bold text-xl">🚧</span>
      </div>
      <h1 className="text-3xl font-bold text-gray-900 mb-2">{title}</h1>
      <p className="text-gray-600 mb-4">
        This page is under development and will be available soon.
      </p>
      <p className="text-sm text-gray-500">
        Check back later for updates or navigate to other sections using the
        sidebar.
      </p>
    </div>
  );
};

/**
 * 404 Not Found page component
 */
const NotFoundPage = () => {
  return (
    <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
      <div className="w-16 h-16 bg-gray-200 rounded-lg flex items-center justify-center mb-4">
        <span className="text-gray-600 font-bold text-xl">404</span>
      </div>
      <h1 className="text-3xl font-bold text-gray-900 mb-2">Page Not Found</h1>
      <p className="text-gray-600 mb-4">
        The page you're looking for doesn't exist.
      </p>
      <a href="/" className="text-blue-600 hover:text-blue-800 font-medium">
        ← Back to Dashboard
      </a>
    </div>
  );
};

export default App;
