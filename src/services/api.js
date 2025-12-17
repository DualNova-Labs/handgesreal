/**
 * API Configuration and Base Service
 * Handles all HTTP requests to the Gesture Talk backend
 */

// API Base URL - change this for production
const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://localhost:8000/api";
const WS_BASE_URL = import.meta.env.VITE_WS_URL || "ws://localhost:8000/api";

/**
 * Get the stored authentication token
 * @returns {string|null} The access token or null
 */
const getToken = () => {
  return localStorage.getItem("gestureToken");
};

/**
 * Get the stored refresh token
 * @returns {string|null} The refresh token or null
 */
const getRefreshToken = () => {
  return localStorage.getItem("gestureRefreshToken");
};

/**
 * Store authentication tokens
 * @param {string} accessToken - The access token
 * @param {string} refreshToken - The refresh token
 */
const setTokens = (accessToken, refreshToken) => {
  localStorage.setItem("gestureToken", accessToken);
  if (refreshToken) {
    localStorage.setItem("gestureRefreshToken", refreshToken);
  }
};

/**
 * Clear stored authentication tokens
 */
const clearTokens = () => {
  localStorage.removeItem("gestureToken");
  localStorage.removeItem("gestureRefreshToken");
  localStorage.removeItem("gestureUser");
};

/**
 * Build request headers with authentication
 * @param {boolean} includeAuth - Whether to include auth header
 * @param {object} additionalHeaders - Additional headers to include
 * @returns {object} Headers object
 */
const buildHeaders = (includeAuth = true, additionalHeaders = {}) => {
  const headers = {
    "Content-Type": "application/json",
    ...additionalHeaders,
  };

  if (includeAuth) {
    const token = getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
  }

  return headers;
};

/**
 * Handle API response and errors
 * @param {Response} response - Fetch response object
 * @returns {Promise<any>} Parsed response data
 */
const handleResponse = async (response) => {
  const contentType = response.headers.get("content-type");
  const isJson = contentType && contentType.includes("application/json");
  const data = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    // Handle 401 Unauthorized - attempt token refresh
    if (response.status === 401) {
      const refreshed = await attemptTokenRefresh();
      if (!refreshed) {
        clearTokens();
        window.location.href = "/login";
      }
      throw new Error("Token expired. Please try again.");
    }

    // Extract error message from response
    const errorMessage =
      isJson && data.detail
        ? data.detail
        : `HTTP error! status: ${response.status}`;

    throw new Error(errorMessage);
  }

  return data;
};

/**
 * Attempt to refresh the access token
 * @returns {Promise<boolean>} Whether refresh was successful
 */
const attemptTokenRefresh = async () => {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return false;

  try {
    const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });

    if (response.ok) {
      const data = await response.json();
      setTokens(data.access_token, data.refresh_token);
      return true;
    }
  } catch (error) {
    console.error("Token refresh failed:", error);
  }

  return false;
};

/**
 * Make an API request
 * @param {string} endpoint - API endpoint (without base URL)
 * @param {object} options - Fetch options
 * @returns {Promise<any>} Response data
 */
const apiRequest = async (endpoint, options = {}) => {
  const {
    method = "GET",
    body,
    headers = {},
    includeAuth = true,
    isFormData = false,
  } = options;

  const requestHeaders = isFormData
    ? { ...headers }
    : buildHeaders(includeAuth, headers);

  if (includeAuth && !isFormData) {
    const token = getToken();
    if (token) {
      requestHeaders["Authorization"] = `Bearer ${token}`;
    }
  }

  const config = {
    method,
    headers: requestHeaders,
  };

  if (body) {
    config.body = isFormData ? body : JSON.stringify(body);
  }

  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, config);
    return handleResponse(response);
  } catch (error) {
    // Handle network errors (server not running, no internet, etc.)
    if (error.name === "TypeError" && error.message === "Failed to fetch") {
      throw new Error(
        "Unable to connect to the server. Please make sure the backend is running on http://localhost:8000",
      );
    }
    throw error;
  }
};

/**
 * API Service object with all endpoint methods
 */
const api = {
  // Base URL exports
  baseUrl: API_BASE_URL,
  wsUrl: WS_BASE_URL,

  // ==================== AUTH ====================
  auth: {
    /**
     * Login user
     * @param {string} email - User email
     * @param {string} password - User password
     * @param {boolean} rememberMe - Extended session
     */
    login: async (email, password, rememberMe = false) => {
      const data = await apiRequest("/auth/login", {
        method: "POST",
        body: { email, password, remember_me: rememberMe },
        includeAuth: false,
      });

      if (data.token) {
        setTokens(data.token.access_token, data.token.refresh_token);
        if (data.user) {
          localStorage.setItem("gestureUser", JSON.stringify(data.user));
        }
      }

      return data;
    },

    /**
     * Register new user
     * @param {object} userData - User registration data
     */
    signup: async (userData) => {
      const data = await apiRequest("/auth/signup", {
        method: "POST",
        body: userData,
        includeAuth: false,
      });

      if (data.token) {
        setTokens(data.token.access_token, data.token.refresh_token);
        if (data.user) {
          localStorage.setItem("gestureUser", JSON.stringify(data.user));
        }
      }

      return data;
    },

    /**
     * Logout current user
     */
    logout: async () => {
      try {
        await apiRequest("/auth/logout", { method: "POST" });
      } finally {
        clearTokens();
      }
    },

    /**
     * Get current user info
     */
    me: () => apiRequest("/auth/me"),

    /**
     * Verify if current token is valid
     */
    verifyToken: () => apiRequest("/auth/verify-token", { method: "POST" }),

    /**
     * Refresh access token
     */
    refresh: async () => {
      const refreshToken = getRefreshToken();
      const data = await apiRequest("/auth/refresh", {
        method: "POST",
        body: { refresh_token: refreshToken },
        includeAuth: false,
      });

      if (data.access_token) {
        setTokens(data.access_token, data.refresh_token);
      }

      return data;
    },
  },

  // ==================== USERS ====================
  users: {
    /**
     * Get current user profile with stats
     */
    getProfile: () => apiRequest("/users/me"),

    /**
     * Update current user profile
     * @param {object} updates - Profile updates
     */
    updateProfile: (updates) =>
      apiRequest("/users/me", {
        method: "PUT",
        body: updates,
      }),

    /**
     * Update user preferences
     * @param {object} preferences - Preference updates
     */
    updatePreferences: (preferences) =>
      apiRequest("/users/me/preferences", {
        method: "PUT",
        body: preferences,
      }),

    /**
     * Change user password
     * @param {string} currentPassword - Current password
     * @param {string} newPassword - New password
     */
    changePassword: (currentPassword, newPassword) =>
      apiRequest("/users/me/password", {
        method: "PUT",
        body: { current_password: currentPassword, new_password: newPassword },
      }),

    /**
     * Get all users (admin only)
     * @param {object} params - Query parameters
     */
    list: (params = {}) => {
      const queryString = new URLSearchParams(params).toString();
      return apiRequest(`/users?${queryString}`);
    },

    /**
     * Get user by ID (admin only)
     * @param {number} userId - User ID
     */
    getById: (userId) => apiRequest(`/users/${userId}`),
  },

  // ==================== GESTURES ====================
  gestures: {
    /**
     * Get paginated list of gestures
     * @param {object} params - Query parameters
     */
    list: (params = {}) => {
      const queryString = new URLSearchParams(params).toString();
      return apiRequest(`/gestures?${queryString}`);
    },

    /**
     * Get gestures formatted for library display
     * @param {string} search - Search query
     * @param {string} category - Category filter
     */
    getLibrary: (search = "", category = "") => {
      const params = new URLSearchParams();
      if (search) params.append("search", search);
      if (category && category !== "All") params.append("category", category);
      return apiRequest(`/gestures/library?${params.toString()}`);
    },

    /**
     * Get all categories
     */
    getCategories: () => apiRequest("/gestures/categories"),

    /**
     * Get gesture by ID
     * @param {number} gestureId - Gesture ID
     */
    getById: (gestureId) => apiRequest(`/gestures/${gestureId}`),

    /**
     * Get gesture statistics
     */
    getStats: () => apiRequest("/gestures/stats"),

    /**
     * Create new gesture (admin only)
     * @param {object} gestureData - Gesture data
     */
    create: (gestureData) =>
      apiRequest("/gestures", {
        method: "POST",
        body: gestureData,
      }),

    /**
     * Update gesture (admin only)
     * @param {number} gestureId - Gesture ID
     * @param {object} updates - Gesture updates
     */
    update: (gestureId, updates) =>
      apiRequest(`/gestures/${gestureId}`, {
        method: "PUT",
        body: updates,
      }),

    /**
     * Delete gesture (admin only)
     * @param {number} gestureId - Gesture ID
     */
    delete: (gestureId) =>
      apiRequest(`/gestures/${gestureId}`, {
        method: "DELETE",
      }),

    /**
     * Search gestures
     * @param {object} searchParams - Search parameters
     */
    search: (searchParams) =>
      apiRequest("/gestures/search", {
        method: "POST",
        body: searchParams,
      }),
  },

  // ==================== RECOGNITION ====================
  recognition: {
    /**
     * Recognize gesture from a single frame
     * @param {object} frameData - Frame data with base64 image
     */
    recognize: (frameData) =>
      apiRequest("/recognition/recognize", {
        method: "POST",
        body: frameData,
      }),

    /**
     * Recognize gestures from multiple frames
     * @param {object} batchData - Batch recognition data
     */
    recognizeBatch: (batchData) =>
      apiRequest("/recognition/recognize/batch", {
        method: "POST",
        body: batchData,
      }),

    /**
     * Upload and recognize from image file
     * @param {File} file - Image file
     * @param {boolean} includeLandmarks - Include landmarks in response
     */
    recognizeImage: async (file, includeLandmarks = false) => {
      const formData = new FormData();
      formData.append("file", file);

      const params = new URLSearchParams();
      params.append("include_landmarks", includeLandmarks);

      return apiRequest(`/recognition/recognize/image?${params.toString()}`, {
        method: "POST",
        body: formData,
        isFormData: true,
      });
    },

    /**
     * Get recognition configuration
     */
    getConfig: () => apiRequest("/recognition/config"),

    /**
     * Start a new recognition session
     * @param {string} sessionName - Optional session name
     */
    startSession: (sessionName = null) =>
      apiRequest("/recognition/session/start", {
        method: "POST",
        body: sessionName ? { session_name: sessionName } : {},
      }),

    /**
     * End a recognition session
     * @param {number} sessionId - Session ID
     */
    endSession: (sessionId) =>
      apiRequest(`/recognition/session/${sessionId}/end`, {
        method: "POST",
      }),

    /**
     * Get demo gestures list
     */
    getDemoGestures: () => apiRequest("/recognition/demo/gestures"),

    /**
     * Create WebSocket connection for real-time recognition
     * @param {string} sessionId - Session ID
     * @returns {WebSocket} WebSocket connection
     */
    createWebSocket: (sessionId) => {
      const token = getToken();
      const wsUrl = `${WS_BASE_URL}/recognition/ws/${sessionId}`;
      return new WebSocket(wsUrl);
    },
  },

  // ==================== TRANSLATIONS ====================
  translations: {
    /**
     * Get paginated translation history
     * @param {object} params - Query parameters
     */
    list: (params = {}) => {
      const queryString = new URLSearchParams(params).toString();
      return apiRequest(`/translations?${queryString}`);
    },

    /**
     * Get recent translation history
     * @param {number} limit - Number of items
     * @param {string} filterType - Time filter
     */
    getHistory: (limit = 50, filterType = null) => {
      const params = new URLSearchParams();
      params.append("limit", limit);
      if (filterType) params.append("filter_type", filterType);
      return apiRequest(`/translations/history?${params.toString()}`);
    },

    /**
     * Get translation statistics
     */
    getStats: () => apiRequest("/translations/stats"),

    /**
     * Get translation by ID
     * @param {number} translationId - Translation ID
     */
    getById: (translationId) => apiRequest(`/translations/${translationId}`),

    /**
     * Create new translation record
     * @param {object} translationData - Translation data
     */
    create: (translationData) =>
      apiRequest("/translations", {
        method: "POST",
        body: translationData,
      }),

    /**
     * Delete a translation
     * @param {number} translationId - Translation ID
     */
    delete: (translationId) =>
      apiRequest(`/translations/${translationId}`, {
        method: "DELETE",
      }),

    /**
     * Delete multiple translations
     * @param {number[]} translationIds - Array of translation IDs
     */
    deleteMultiple: (translationIds) =>
      apiRequest("/translations", {
        method: "DELETE",
        body: translationIds,
      }),

    /**
     * Export translations
     * @param {object} exportOptions - Export options
     */
    export: (exportOptions) =>
      apiRequest("/translations/export", {
        method: "POST",
        body: exportOptions,
      }),

    /**
     * Search translations
     * @param {object} searchParams - Search parameters
     */
    search: (searchParams) =>
      apiRequest("/translations/search", {
        method: "POST",
        body: searchParams,
      }),

    // Session management
    sessions: {
      /**
       * Get all sessions
       * @param {object} params - Query parameters
       */
      list: (params = {}) => {
        const queryString = new URLSearchParams(params).toString();
        return apiRequest(`/translations/sessions?${queryString}`);
      },

      /**
       * Get session by ID
       * @param {number} sessionId - Session ID
       */
      getById: (sessionId) => apiRequest(`/translations/sessions/${sessionId}`),

      /**
       * Create new session
       * @param {string} sessionName - Session name
       */
      create: (sessionName = null) =>
        apiRequest("/translations/sessions", {
          method: "POST",
          body: { session_name: sessionName },
        }),

      /**
       * End a session
       * @param {number} sessionId - Session ID
       */
      end: (sessionId) =>
        apiRequest(`/translations/sessions/${sessionId}/end`, {
          method: "POST",
        }),

      /**
       * Delete a session
       * @param {number} sessionId - Session ID
       */
      delete: (sessionId) =>
        apiRequest(`/translations/sessions/${sessionId}`, {
          method: "DELETE",
        }),
    },
  },

  // ==================== MODELS ====================
  models: {
    /**
     * Get paginated list of models
     * @param {object} params - Query parameters
     */
    list: (params = {}) => {
      const queryString = new URLSearchParams(params).toString();
      return apiRequest(`/models?${queryString}`);
    },

    /**
     * Get models formatted for list display
     */
    getListItems: () => apiRequest("/models/list"),

    /**
     * Get default model
     */
    getDefault: () => apiRequest("/models/default"),

    /**
     * Get model by ID
     * @param {number} modelId - Model ID
     */
    getById: (modelId) => apiRequest(`/models/${modelId}`),

    /**
     * Get model metrics
     * @param {number} modelId - Model ID
     */
    getMetrics: (modelId) => apiRequest(`/models/${modelId}/metrics`),

    /**
     * Deploy a model
     * @param {number} modelId - Model ID
     * @param {boolean} setAsDefault - Set as default
     */
    deploy: (modelId, setAsDefault = true) =>
      apiRequest(`/models/${modelId}/deploy`, {
        method: "POST",
        body: { model_id: modelId, set_as_default: setAsDefault },
      }),

    /**
     * Evaluate a model
     * @param {number} modelId - Model ID
     * @param {object} evalOptions - Evaluation options
     */
    evaluate: (modelId, evalOptions = {}) =>
      apiRequest(`/models/${modelId}/evaluate`, {
        method: "POST",
        body: { model_id: modelId, ...evalOptions },
      }),

    /**
     * Compare multiple models
     * @param {number[]} modelIds - Array of model IDs
     */
    compare: (modelIds) =>
      apiRequest("/models/compare", {
        method: "POST",
        body: { model_ids: modelIds },
      }),

    /**
     * Upload a new model (admin only)
     * @param {File} file - Model file
     * @param {object} metadata - Model metadata
     */
    upload: async (file, metadata) => {
      const formData = new FormData();
      formData.append("file", file);

      const params = new URLSearchParams(metadata);

      return apiRequest(`/models/upload?${params.toString()}`, {
        method: "POST",
        body: formData,
        isFormData: true,
      });
    },

    /**
     * Delete a model (admin only)
     * @param {number} modelId - Model ID
     */
    delete: (modelId) =>
      apiRequest(`/models/${modelId}`, {
        method: "DELETE",
      }),
  },

  // ==================== TRAINING ====================
  training: {
    /**
     * Get training jobs
     * @param {object} params - Query parameters
     */
    getJobs: (params = {}) => {
      const queryString = new URLSearchParams(params).toString();
      return apiRequest(`/training/jobs?${queryString}`);
    },

    /**
     * Get training job by ID
     * @param {number} jobId - Job ID
     */
    getJob: (jobId) => apiRequest(`/training/jobs/${jobId}`),

    /**
     * Get training progress
     * @param {number} jobId - Job ID
     */
    getProgress: (jobId) => apiRequest(`/training/jobs/${jobId}/progress`),

    /**
     * Get training metrics history
     * @param {number} jobId - Job ID
     */
    getMetrics: (jobId) => apiRequest(`/training/jobs/${jobId}/metrics`),

    /**
     * Start a new training job
     * @param {object} config - Training configuration
     */
    start: (config) =>
      apiRequest("/training/start", {
        method: "POST",
        body: { config },
      }),

    /**
     * Stop a training job
     * @param {number} jobId - Job ID
     * @param {boolean} saveCheckpoint - Save checkpoint before stopping
     */
    stop: (jobId, saveCheckpoint = true) =>
      apiRequest("/training/stop", {
        method: "POST",
        body: { job_id: jobId, save_checkpoint: saveCheckpoint },
      }),

    /**
     * Pause a training job
     * @param {number} jobId - Job ID
     */
    pause: (jobId) =>
      apiRequest(`/training/jobs/${jobId}/pause`, {
        method: "POST",
      }),

    /**
     * Resume a training job
     * @param {number} jobId - Job ID
     */
    resume: (jobId) =>
      apiRequest(`/training/jobs/${jobId}/resume`, {
        method: "POST",
      }),

    /**
     * Delete a training job
     * @param {number} jobId - Job ID
     */
    deleteJob: (jobId) =>
      apiRequest(`/training/jobs/${jobId}`, {
        method: "DELETE",
      }),

    /**
     * Get training system status
     */
    getStatus: () => apiRequest("/training/status"),

    /**
     * Get demo training metrics
     */
    getDemoMetrics: () => apiRequest("/training/demo/metrics"),

    // Dataset management
    datasets: {
      /**
       * Get available datasets
       */
      list: () => apiRequest("/training/datasets"),

      /**
       * Get dataset by ID
       * @param {number} datasetId - Dataset ID
       */
      getById: (datasetId) => apiRequest(`/training/datasets/${datasetId}`),

      /**
       * Create new dataset
       * @param {object} datasetData - Dataset data
       */
      create: (datasetData) =>
        apiRequest("/training/datasets", {
          method: "POST",
          body: datasetData,
        }),

      /**
       * Upload samples to dataset
       * @param {number} datasetId - Dataset ID
       * @param {File[]} files - Sample files
       * @param {string} gestureLabel - Gesture label
       */
      uploadSamples: async (datasetId, files, gestureLabel) => {
        const formData = new FormData();
        files.forEach((file) => formData.append("files", file));

        const params = new URLSearchParams({ gesture_label: gestureLabel });

        return apiRequest(
          `/training/datasets/${datasetId}/upload?${params.toString()}`,
          {
            method: "POST",
            body: formData,
            isFormData: true,
          },
        );
      },

      /**
       * Delete a dataset
       * @param {number} datasetId - Dataset ID
       */
      delete: (datasetId) =>
        apiRequest(`/training/datasets/${datasetId}`, {
          method: "DELETE",
        }),
    },
  },

  // ==================== STATS ====================
  stats: {
    /**
     * Get dashboard statistics
     */
    getDashboard: () => apiRequest("/stats/dashboard"),

    /**
     * Get system status
     */
    getSystemStatus: () => apiRequest("/stats/system"),

    /**
     * Get recent activity
     * @param {number} limit - Number of activities
     */
    getActivity: (limit = 10) => apiRequest(`/stats/activity?limit=${limit}`),

    /**
     * Get analytics summary
     * @param {number} days - Number of days to analyze
     */
    getAnalytics: (days = 7) =>
      apiRequest(`/stats/analytics/summary?days=${days}`),

    /**
     * Get user-specific analytics
     */
    getUserAnalytics: () => apiRequest("/stats/analytics/user"),

    /**
     * Get stats overview
     */
    getOverview: () => apiRequest("/stats/overview"),

    /**
     * Health check
     */
    health: () => apiRequest("/stats/health"),
  },

  // ==================== UTILITIES ====================
  utils: {
    getToken,
    getRefreshToken,
    setTokens,
    clearTokens,
    isAuthenticated: () => !!getToken(),
  },
};

export default api;
export { API_BASE_URL, WS_BASE_URL, getToken, clearTokens };
