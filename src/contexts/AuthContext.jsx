import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
} from "react";
import api from "@/services/api";

/**
 * Authentication Context for managing user state
 * Provides login, logout, and user authentication state management
 * Connected to the Gesture Talk backend API
 */
const AuthContext = createContext();

/**
 * Custom hook to use authentication context
 * @returns {Object} Authentication context value
 */
export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
};

/**
 * Authentication Provider Component
 * @param {Object} props - Component props
 * @param {React.ReactNode} props.children - Child components
 */
export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [error, setError] = useState(null);

  /**
   * Check for existing authentication on component mount
   */
  useEffect(() => {
    const checkAuth = async () => {
      try {
        const storedUser = localStorage.getItem("gestureUser");
        const storedToken = localStorage.getItem("gestureToken");

        if (storedUser && storedToken) {
          // Verify token is still valid
          try {
            const userData = await api.auth.me();
            setUser(userData);
            setIsAuthenticated(true);
          } catch (err) {
            // Token invalid or expired, try to refresh
            try {
              await api.auth.refresh();
              const userData = await api.auth.me();
              setUser(userData);
              setIsAuthenticated(true);
            } catch (refreshErr) {
              // Refresh failed, clear stored data
              console.error("Token refresh failed:", refreshErr);
              api.utils.clearTokens();
              setUser(null);
              setIsAuthenticated(false);
            }
          }
        }
      } catch (error) {
        console.error("Error checking authentication:", error);
        api.utils.clearTokens();
        setUser(null);
        setIsAuthenticated(false);
      } finally {
        setLoading(false);
      }
    };

    checkAuth();
  }, []);

  /**
   * Login function
   * @param {string} email - User email
   * @param {string} password - User password
   * @param {boolean} rememberMe - Extended session
   * @returns {Promise<Object>} - Result object with success status
   */
  const login = useCallback(async (email, password, rememberMe = false) => {
    try {
      setLoading(true);
      setError(null);

      const response = await api.auth.login(email, password, rememberMe);

      if (response.success) {
        setUser(response.user);
        setIsAuthenticated(true);
        return { success: true };
      } else {
        setError(response.message || "Login failed");
        return { success: false, error: response.message || "Login failed" };
      }
    } catch (error) {
      console.error("Login error:", error);
      const errorMessage = error.message || "Login failed. Please try again.";
      setError(errorMessage);
      return { success: false, error: errorMessage };
    } finally {
      setLoading(false);
    }
  }, []);

  /**
   * Signup function
   * @param {Object} userData - User registration data
   * @returns {Promise<Object>} - Result object with success status
   */
  const signup = useCallback(async (userData) => {
    try {
      setLoading(true);
      setError(null);

      const response = await api.auth.signup(userData);

      if (response.success) {
        setUser(response.user);
        setIsAuthenticated(true);
        return { success: true };
      } else {
        setError(response.message || "Signup failed");
        return { success: false, error: response.message || "Signup failed" };
      }
    } catch (error) {
      console.error("Signup error:", error);
      const errorMessage = error.message || "Signup failed. Please try again.";
      setError(errorMessage);
      return { success: false, error: errorMessage };
    } finally {
      setLoading(false);
    }
  }, []);

  /**
   * Logout function
   */
  const logout = useCallback(async () => {
    try {
      await api.auth.logout();
    } catch (error) {
      console.error("Logout error:", error);
    } finally {
      // Always clear local state regardless of API call result
      setUser(null);
      setIsAuthenticated(false);
      setError(null);
    }
  }, []);

  /**
   * Update user profile
   * @param {Object} updatedData - Updated user data
   * @returns {Promise<Object>} - Result object with success status
   */
  const updateProfile = useCallback(async (updatedData) => {
    try {
      setLoading(true);
      setError(null);

      const updatedUser = await api.users.updateProfile(updatedData);

      // Update local storage
      localStorage.setItem("gestureUser", JSON.stringify(updatedUser));
      setUser(updatedUser);

      return { success: true, user: updatedUser };
    } catch (error) {
      console.error("Profile update error:", error);
      const errorMessage = error.message || "Failed to update profile";
      setError(errorMessage);
      return { success: false, error: errorMessage };
    } finally {
      setLoading(false);
    }
  }, []);

  /**
   * Update user preferences
   * @param {Object} preferences - New preferences
   * @returns {Promise<Object>} - Result object with success status
   */
  const updatePreferences = useCallback(async (preferences) => {
    try {
      const updatedUser = await api.users.updatePreferences(preferences);

      // Update local storage
      localStorage.setItem("gestureUser", JSON.stringify(updatedUser));
      setUser(updatedUser);

      return { success: true, user: updatedUser };
    } catch (error) {
      console.error("Preferences update error:", error);
      return { success: false, error: error.message };
    }
  }, []);

  /**
   * Change user password
   * @param {string} currentPassword - Current password
   * @param {string} newPassword - New password
   * @returns {Promise<Object>} - Result object with success status
   */
  const changePassword = useCallback(async (currentPassword, newPassword) => {
    try {
      setLoading(true);
      setError(null);

      await api.users.changePassword(currentPassword, newPassword);

      return { success: true };
    } catch (error) {
      console.error("Password change error:", error);
      const errorMessage = error.message || "Failed to change password";
      setError(errorMessage);
      return { success: false, error: errorMessage };
    } finally {
      setLoading(false);
    }
  }, []);

  /**
   * Refresh user data from the server
   * @returns {Promise<Object>} - Result object with success status
   */
  const refreshUser = useCallback(async () => {
    try {
      const userData = await api.users.getProfile();
      localStorage.setItem("gestureUser", JSON.stringify(userData));
      setUser(userData);
      return { success: true, user: userData };
    } catch (error) {
      console.error("Error refreshing user:", error);
      return { success: false, error: error.message };
    }
  }, []);

  /**
   * Clear any authentication errors
   */
  const clearError = useCallback(() => {
    setError(null);
  }, []);

  const value = {
    user,
    isAuthenticated,
    loading,
    error,
    login,
    signup,
    logout,
    updateProfile,
    updatePreferences,
    changePassword,
    refreshUser,
    clearError,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export default AuthContext;
