/**
 * Custom hooks for API data fetching and state management
 * Provides convenient hooks for common API operations
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import api from '@/services/api';

/**
 * Generic hook for fetching data from API
 * @param {Function} fetchFn - API function to call
 * @param {Array} deps - Dependencies array
 * @param {Object} options - Hook options
 * @returns {Object} - { data, loading, error, refetch }
 */
export const useApi = (fetchFn, deps = [], options = {}) => {
  const {
    immediate = true,
    initialData = null,
    onSuccess,
    onError,
  } = options;

  const [data, setData] = useState(initialData);
  const [loading, setLoading] = useState(immediate);
  const [error, setError] = useState(null);
  const mountedRef = useRef(true);

  const fetch = useCallback(async (...args) => {
    try {
      setLoading(true);
      setError(null);

      const result = await fetchFn(...args);

      if (mountedRef.current) {
        setData(result);
        onSuccess?.(result);
      }

      return result;
    } catch (err) {
      if (mountedRef.current) {
        setError(err.message || 'An error occurred');
        onError?.(err);
      }
      throw err;
    } finally {
      if (mountedRef.current) {
        setLoading(false);
      }
    }
  }, [fetchFn, onSuccess, onError]);

  const refetch = useCallback((...args) => {
    return fetch(...args);
  }, [fetch]);

  useEffect(() => {
    mountedRef.current = true;

    if (immediate) {
      fetch();
    }

    return () => {
      mountedRef.current = false;
    };
  }, deps);

  return { data, loading, error, refetch, setData };
};

/**
 * Hook for fetching dashboard statistics
 * @returns {Object} - Dashboard stats data and controls
 */
export const useDashboardStats = () => {
  return useApi(() => api.stats.getDashboard(), [], {
    initialData: null,
  });
};

/**
 * Hook for fetching system status
 * @returns {Object} - System status data and controls
 */
export const useSystemStatus = () => {
  return useApi(() => api.stats.getSystemStatus(), [], {
    initialData: null,
  });
};

/**
 * Hook for fetching recent activity
 * @param {number} limit - Number of activities to fetch
 * @returns {Object} - Activity data and controls
 */
export const useRecentActivity = (limit = 10) => {
  return useApi(() => api.stats.getActivity(limit), [limit], {
    initialData: { activities: [], total: 0 },
  });
};

/**
 * Hook for fetching gesture library
 * @param {string} search - Search query
 * @param {string} category - Category filter
 * @returns {Object} - Gestures data and controls
 */
export const useGestureLibrary = (search = '', category = '') => {
  return useApi(
    () => api.gestures.getLibrary(search, category),
    [search, category],
    { initialData: [] }
  );
};

/**
 * Hook for fetching gesture categories
 * @returns {Object} - Categories data and controls
 */
export const useGestureCategories = () => {
  return useApi(() => api.gestures.getCategories(), [], {
    initialData: [],
  });
};

/**
 * Hook for fetching translation history
 * @param {Object} params - Query parameters
 * @returns {Object} - Translations data and controls
 */
export const useTranslationHistory = (params = {}) => {
  const queryString = JSON.stringify(params);
  return useApi(
    () => api.translations.list(params),
    [queryString],
    {
      initialData: {
        translations: [],
        total: 0,
        page: 1,
        page_size: 20,
        total_pages: 0,
      },
    }
  );
};

/**
 * Hook for fetching translation statistics
 * @returns {Object} - Translation stats data and controls
 */
export const useTranslationStats = () => {
  return useApi(() => api.translations.getStats(), [], {
    initialData: null,
  });
};

/**
 * Hook for fetching ML models list
 * @returns {Object} - Models data and controls
 */
export const useModels = () => {
  return useApi(() => api.models.getListItems(), [], {
    initialData: [],
  });
};

/**
 * Hook for fetching training datasets
 * @returns {Object} - Datasets data and controls
 */
export const useDatasets = () => {
  return useApi(() => api.training.datasets.list(), [], {
    initialData: [],
  });
};

/**
 * Hook for fetching training jobs
 * @param {Object} params - Query parameters
 * @returns {Object} - Training jobs data and controls
 */
export const useTrainingJobs = (params = {}) => {
  const queryString = JSON.stringify(params);
  return useApi(
    () => api.training.getJobs(params),
    [queryString],
    {
      initialData: {
        jobs: [],
        total: 0,
        page: 1,
        page_size: 20,
        total_pages: 0,
      },
    }
  );
};

/**
 * Hook for fetching user profile
 * @returns {Object} - User profile data and controls
 */
export const useUserProfile = () => {
  return useApi(() => api.users.getProfile(), [], {
    initialData: null,
  });
};

/**
 * Hook for fetching user analytics
 * @returns {Object} - User analytics data and controls
 */
export const useUserAnalytics = () => {
  return useApi(() => api.stats.getUserAnalytics(), [], {
    initialData: null,
  });
};

/**
 * Hook for managing mutations (POST, PUT, DELETE)
 * @param {Function} mutationFn - API mutation function
 * @param {Object} options - Hook options
 * @returns {Object} - { mutate, loading, error, data, reset }
 */
export const useMutation = (mutationFn, options = {}) => {
  const { onSuccess, onError } = options;

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [data, setData] = useState(null);

  const mutate = useCallback(async (...args) => {
    try {
      setLoading(true);
      setError(null);

      const result = await mutationFn(...args);
      setData(result);
      onSuccess?.(result);

      return result;
    } catch (err) {
      const errorMessage = err.message || 'An error occurred';
      setError(errorMessage);
      onError?.(err);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [mutationFn, onSuccess, onError]);

  const reset = useCallback(() => {
    setLoading(false);
    setError(null);
    setData(null);
  }, []);

  return { mutate, loading, error, data, reset };
};

/**
 * Hook for gesture recognition operations
 * @returns {Object} - Recognition controls and state
 */
export const useRecognition = () => {
  const [sessionId, setSessionId] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [currentGesture, setCurrentGesture] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState(null);

  const startSession = useCallback(async (name = null) => {
    try {
      const result = await api.recognition.startSession(name);
      setSessionId(result.db_session_id);
      setIsRecording(true);
      setError(null);
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, []);

  const endSession = useCallback(async () => {
    if (sessionId) {
      try {
        const result = await api.recognition.endSession(sessionId);
        setSessionId(null);
        setIsRecording(false);
        return result;
      } catch (err) {
        setError(err.message);
        throw err;
      }
    }
  }, [sessionId]);

  const recognizeFrame = useCallback(async (imageData, options = {}) => {
    try {
      const result = await api.recognition.recognize({
        frame: { image_data: imageData },
        session_id: sessionId ? `session_${sessionId}` : null,
        ...options,
      });

      if (result.success && result.result) {
        setCurrentGesture(result.result);
        setHistory(prev => [
          {
            id: Date.now(),
            gesture: result.result.gesture,
            confidence: result.result.confidence,
            timestamp: new Date().toLocaleTimeString(),
          },
          ...prev.slice(0, 9),
        ]);
      }

      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, [sessionId]);

  const clearHistory = useCallback(() => {
    setHistory([]);
    setCurrentGesture(null);
  }, []);

  return {
    sessionId,
    isRecording,
    currentGesture,
    history,
    error,
    startSession,
    endSession,
    recognizeFrame,
    clearHistory,
  };
};

/**
 * Hook for WebSocket connection to recognition service
 * @param {string} sessionId - Session ID for connection
 * @returns {Object} - WebSocket controls and state
 */
export const useRecognitionWebSocket = (sessionId) => {
  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState(null);
  const [error, setError] = useState(null);
  const wsRef = useRef(null);

  const connect = useCallback(() => {
    if (!sessionId) return;

    try {
      wsRef.current = api.recognition.createWebSocket(sessionId);

      wsRef.current.onopen = () => {
        setIsConnected(true);
        setError(null);
      };

      wsRef.current.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          setLastMessage(data);
        } catch (err) {
          console.error('Failed to parse WebSocket message:', err);
        }
      };

      wsRef.current.onerror = (event) => {
        setError('WebSocket connection error');
        console.error('WebSocket error:', event);
      };

      wsRef.current.onclose = () => {
        setIsConnected(false);
      };
    } catch (err) {
      setError(err.message);
    }
  }, [sessionId]);

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
  }, []);

  const sendFrame = useCallback((imageData) => {
    if (wsRef.current && isConnected) {
      wsRef.current.send(JSON.stringify({
        type: 'frame',
        payload: { image_data: imageData },
      }));
    }
  }, [isConnected]);

  const sendHeartbeat = useCallback(() => {
    if (wsRef.current && isConnected) {
      wsRef.current.send(JSON.stringify({
        type: 'heartbeat',
      }));
    }
  }, [isConnected]);

  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return {
    isConnected,
    lastMessage,
    error,
    connect,
    disconnect,
    sendFrame,
    sendHeartbeat,
  };
};

/**
 * Hook for polling data at intervals
 * @param {Function} fetchFn - API function to call
 * @param {number} interval - Polling interval in ms
 * @param {boolean} enabled - Whether polling is enabled
 * @returns {Object} - { data, loading, error, refetch }
 */
export const usePolling = (fetchFn, interval = 5000, enabled = true) => {
  const { data, loading, error, refetch } = useApi(fetchFn, [], {
    immediate: enabled,
  });

  useEffect(() => {
    if (!enabled) return;

    const intervalId = setInterval(() => {
      refetch();
    }, interval);

    return () => clearInterval(intervalId);
  }, [enabled, interval, refetch]);

  return { data, loading, error, refetch };
};

/**
 * Hook for training progress polling
 * @param {number} jobId - Training job ID
 * @param {boolean} enabled - Whether to poll
 * @returns {Object} - Training progress data and controls
 */
export const useTrainingProgress = (jobId, enabled = true) => {
  return usePolling(
    () => api.training.getProgress(jobId),
    2000,
    enabled && !!jobId
  );
};

export default useApi;
