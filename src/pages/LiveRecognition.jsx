import React, { useState, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Camera,
  CameraOff,
  Mic,
  MicOff,
  Play,
  Pause,
  Square,
  Settings,
  Volume2,
  Download,
  RefreshCw,
  Wifi,
  WifiOff,
} from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import api from "@/services/api";

/**
 * Live Recognition page component
 * Provides real-time gesture recognition interface with camera feed
 * Connected to the Gesture Talk backend API
 */
const LiveRecognition = () => {
  // Component state
  const [isRecording, setIsRecording] = useState(false);
  const [cameraActive, setCameraActive] = useState(false);
  const [micActive, setMicActive] = useState(true);
  const [currentGesture, setCurrentGesture] = useState("");
  const [translatedText, setTranslatedText] = useState("");
  const [confidence, setConfidence] = useState(0);
  const [sessionTime, setSessionTime] = useState(0);
  const [sessionId, setSessionId] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState(null);

  // Recognition history
  const [gestureHistory, setGestureHistory] = useState([]);

  // Refs
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const wsRef = useRef(null);
  const recognitionIntervalRef = useRef(null);

  /**
   * Start the camera stream
   */
  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 640 },
          height: { ideal: 480 },
          facingMode: "user",
        },
      });

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        streamRef.current = stream;
      }

      setCameraActive(true);
      setError(null);
    } catch (err) {
      console.error("Error accessing camera:", err);
      setError(
        "Failed to access camera. Please ensure camera permissions are granted.",
      );
    }
  };

  /**
   * Stop the camera stream
   */
  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }

    setCameraActive(false);
    setIsRecording(false);
  };

  /**
   * Toggle camera on/off
   */
  const toggleCamera = async () => {
    if (cameraActive) {
      stopCamera();
    } else {
      await startCamera();
    }
  };

  /**
   * Start a recognition session
   */
  const startSession = async () => {
    try {
      const result = await api.recognition.startSession();
      setSessionId(result.db_session_id);
      setError(null);
      return result.db_session_id;
    } catch (err) {
      console.error("Failed to start session:", err);
      setError("Failed to start recognition session");
      return null;
    }
  };

  /**
   * End the current recognition session
   */
  const endSession = async () => {
    if (sessionId) {
      try {
        await api.recognition.endSession(sessionId);
        setSessionId(null);
      } catch (err) {
        console.error("Failed to end session:", err);
      }
    }
  };

  /**
   * Connect to WebSocket for real-time recognition
   */
  const connectWebSocket = (sid) => {
    const wsUrl = `${api.wsUrl}/recognition/ws/session_${sid}`;

    try {
      wsRef.current = new WebSocket(wsUrl);

      wsRef.current.onopen = () => {
        console.log("WebSocket connected");
        setIsConnected(true);
        setError(null);
      };

      wsRef.current.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          handleWebSocketMessage(data);
        } catch (err) {
          console.error("Failed to parse WebSocket message:", err);
        }
      };

      wsRef.current.onerror = (event) => {
        console.error("WebSocket error:", event);
        setError("Connection error. Falling back to REST API.");
        setIsConnected(false);
      };

      wsRef.current.onclose = () => {
        console.log("WebSocket disconnected");
        setIsConnected(false);
      };
    } catch (err) {
      console.error("Failed to connect WebSocket:", err);
      setIsConnected(false);
    }
  };

  /**
   * Handle incoming WebSocket messages
   */
  const handleWebSocketMessage = (data) => {
    if (data.type === "recognition" && data.payload) {
      const { gesture, confidence: conf, translated_text } = data.payload;

      if (data.payload.success) {
        setCurrentGesture(gesture);
        setConfidence(conf);
        setTranslatedText((prev) => prev + " " + (translated_text || gesture));

        // Add to history
        const newEntry = {
          id: Date.now(),
          gesture: gesture,
          confidence: Math.round(conf),
          timestamp: new Date().toLocaleTimeString(),
        };
        setGestureHistory((prev) => [newEntry, ...prev.slice(0, 9)]);
      }
    } else if (data.type === "error") {
      console.error("Recognition error:", data.payload?.error);
    }
  };

  /**
   * Disconnect WebSocket
   */
  const disconnectWebSocket = () => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
  };

  /**
   * Capture current video frame as base64
   */
  const captureFrame = () => {
    if (!videoRef.current || !canvasRef.current) return null;

    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");

    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;

    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    return canvas.toDataURL("image/jpeg", 0.8);
  };

  /**
   * Send frame via WebSocket
   */
  const sendFrameViaWebSocket = () => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;

    const imageData = captureFrame();
    if (imageData) {
      wsRef.current.send(
        JSON.stringify({
          type: "frame",
          payload: { image_data: imageData },
        }),
      );
    }
  };

  /**
   * Send frame via REST API (fallback)
   */
  const sendFrameViaRest = async () => {
    const imageData = captureFrame();
    if (!imageData) return;

    try {
      const result = await api.recognition.recognize({
        frame: { image_data: imageData },
        session_id: sessionId ? `session_${sessionId}` : null,
        include_landmarks: false,
        include_audio: false,
      });

      if (result.success && result.result) {
        setCurrentGesture(result.result.gesture);
        setConfidence(result.result.confidence);
        setTranslatedText((prev) => prev + " " + result.result.translated_text);

        const newEntry = {
          id: Date.now(),
          gesture: result.result.gesture,
          confidence: Math.round(result.result.confidence),
          timestamp: new Date().toLocaleTimeString(),
        };
        setGestureHistory((prev) => [newEntry, ...prev.slice(0, 9)]);
      }
    } catch (err) {
      console.error("Recognition error:", err);
    }
  };

  /**
   * Start continuous recognition
   */
  const startRecognition = async () => {
    if (!cameraActive) return;

    // Start session
    const sid = await startSession();
    if (!sid) return;

    setIsRecording(true);

    // Try WebSocket connection
    connectWebSocket(sid);

    // Start sending frames
    recognitionIntervalRef.current = setInterval(() => {
      if (isConnected && wsRef.current?.readyState === WebSocket.OPEN) {
        sendFrameViaWebSocket();
      } else {
        sendFrameViaRest();
      }
    }, 500); // Send frame every 500ms
  };

  /**
   * Stop continuous recognition
   */
  const stopRecognition = async () => {
    if (recognitionIntervalRef.current) {
      clearInterval(recognitionIntervalRef.current);
      recognitionIntervalRef.current = null;
    }

    disconnectWebSocket();
    await endSession();
    setIsRecording(false);
  };

  /**
   * Toggle recording session
   */
  const toggleRecording = () => {
    if (isRecording) {
      stopRecognition();
    } else {
      if (cameraActive) {
        startRecognition();
      }
    }
  };

  // Session timer effect
  useEffect(() => {
    let interval;
    if (isRecording) {
      interval = setInterval(() => {
        setSessionTime((prev) => prev + 1);
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [isRecording]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopCamera();
      stopRecognition();
    };
  }, []);

  /**
   * Format session time display
   */
  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, "0")}:${secs.toString().padStart(2, "0")}`;
  };

  /**
   * Speak translated text using Web Speech API
   */
  const speakText = () => {
    if (translatedText && "speechSynthesis" in window) {
      const utterance = new SpeechSynthesisUtterance(translatedText.trim());
      speechSynthesis.speak(utterance);
    }
  };

  /**
   * Save translated text to file
   */
  const saveTranslation = () => {
    if (!translatedText.trim()) return;

    const blob = new Blob([translatedText.trim()], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `translation_${new Date().toISOString()}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Hidden canvas for frame capture */}
      <canvas ref={canvasRef} style={{ display: "none" }} />

      {/* Page Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-col space-y-2 md:flex-row md:items-center md:justify-between md:space-y-0"
      >
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Live Recognition</h1>
          <p className="text-gray-600">
            Real-time sign language gesture detection and translation
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <Badge
            variant={isConnected ? "success" : "secondary"}
            className="flex items-center space-x-1"
          >
            {isConnected ? (
              <Wifi className="w-3 h-3" />
            ) : (
              <WifiOff className="w-3 h-3" />
            )}
            <span>{isConnected ? "Live" : "REST"}</span>
          </Badge>
          <Badge
            variant={isRecording ? "destructive" : "secondary"}
            className="flex items-center space-x-1"
          >
            <div
              className={`w-2 h-2 rounded-full ${isRecording ? "bg-red-500 animate-pulse" : "bg-gray-400"}`}
            />
            <span>{isRecording ? "Recording" : "Standby"}</span>
          </Badge>
          {isRecording && (
            <Badge variant="outline">{formatTime(sessionTime)}</Badge>
          )}
        </div>
      </motion.div>

      {/* Error Alert */}
      {error && (
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg"
        >
          {error}
        </motion.div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Camera Feed - Main area */}
        <div className="lg:col-span-2 space-y-4">
          {/* Camera Feed Card */}
          <Card>
            <CardHeader className="pb-4">
              <div className="flex items-center justify-between">
                <CardTitle>Camera Feed</CardTitle>
                <div className="flex items-center space-x-2">
                  <Button
                    variant={cameraActive ? "destructive" : "default"}
                    size="sm"
                    onClick={toggleCamera}
                  >
                    {cameraActive ? (
                      <CameraOff className="w-4 h-4 mr-2" />
                    ) : (
                      <Camera className="w-4 h-4 mr-2" />
                    )}
                    {cameraActive ? "Stop Camera" : "Start Camera"}
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div
                className="relative bg-gray-900 rounded-lg overflow-hidden"
                style={{ aspectRatio: "16/9" }}
              >
                {cameraActive ? (
                  <>
                    <video
                      ref={videoRef}
                      autoPlay
                      playsInline
                      muted
                      className="w-full h-full object-cover"
                    />
                    {isRecording && (
                      <motion.div
                        animate={{ scale: [1, 1.1, 1] }}
                        transition={{ repeat: Infinity, duration: 1 }}
                        className="absolute top-4 right-4"
                      >
                        <div className="w-4 h-4 bg-red-500 rounded-full" />
                      </motion.div>
                    )}
                  </>
                ) : (
                  <div className="w-full h-full flex items-center justify-center">
                    <div className="text-gray-400 text-center">
                      <CameraOff className="w-16 h-16 mx-auto mb-4" />
                      <p className="text-lg">Camera Disabled</p>
                      <p className="text-sm">Click "Start Camera" to begin</p>
                    </div>
                  </div>
                )}

                {/* Current Gesture Overlay */}
                <AnimatePresence>
                  {currentGesture && isRecording && (
                    <motion.div
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -20 }}
                      className="absolute bottom-4 left-4 bg-black bg-opacity-75 text-white px-4 py-2 rounded-lg"
                    >
                      <p className="font-semibold">{currentGesture}</p>
                      <p className="text-sm opacity-75">
                        Confidence: {Math.round(confidence)}%
                      </p>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </CardContent>
          </Card>

          {/* Controls */}
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-center space-x-4">
                <Button
                  variant={isRecording ? "destructive" : "default"}
                  size="lg"
                  onClick={toggleRecording}
                  disabled={!cameraActive}
                  className="flex items-center space-x-2"
                >
                  {isRecording ? (
                    <Square className="w-5 h-5" />
                  ) : (
                    <Play className="w-5 h-5" />
                  )}
                  <span>
                    {isRecording ? "Stop Recognition" : "Start Recognition"}
                  </span>
                </Button>

                <Button
                  variant="outline"
                  size="lg"
                  onClick={() => setMicActive(!micActive)}
                >
                  {micActive ? (
                    <Mic className="w-5 h-5" />
                  ) : (
                    <MicOff className="w-5 h-5" />
                  )}
                </Button>

                <Button variant="outline" size="lg">
                  <Settings className="w-5 h-5" />
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Sidebar - Recognition Results */}
        <div className="space-y-4">
          {/* Translated Text */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Translation Output</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="min-h-[100px] p-4 bg-gray-50 rounded-lg border-2 border-dashed border-gray-200">
                  <p className="text-gray-800">
                    {translatedText.trim() ||
                      "Translated text will appear here..."}
                  </p>
                </div>
                <div className="flex space-x-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={speakText}
                    disabled={!translatedText.trim()}
                  >
                    <Volume2 className="w-4 h-4 mr-2" />
                    Speak
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={saveTranslation}
                    disabled={!translatedText.trim()}
                  >
                    <Download className="w-4 h-4 mr-2" />
                    Save
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      setTranslatedText("");
                      setCurrentGesture("");
                      setConfidence(0);
                    }}
                  >
                    <RefreshCw className="w-4 h-4 mr-2" />
                    Clear
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Recognition History */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Recognition History</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3 max-h-80 overflow-y-auto">
                {gestureHistory.map((entry, index) => (
                  <motion.div
                    key={entry.id}
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                  >
                    <div>
                      <p className="font-medium text-sm">{entry.gesture}</p>
                      <p className="text-xs text-gray-500">{entry.timestamp}</p>
                    </div>
                    <Badge
                      variant={
                        entry.confidence > 90
                          ? "success"
                          : entry.confidence > 80
                            ? "warning"
                            : "destructive"
                      }
                      className="text-xs"
                    >
                      {entry.confidence}%
                    </Badge>
                  </motion.div>
                ))}
                {gestureHistory.length === 0 && (
                  <p className="text-center text-gray-500 py-8">
                    No gestures recognized yet
                  </p>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default LiveRecognition;
