import React, { useState, useRef, useEffect, useCallback } from "react";
import { motion } from "framer-motion";
import {
  Camera,
  CameraOff,
  Play,
  Square,
  Volume2,
  Download,
  Trash2,
  Eraser,
  PenTool,
  RotateCcw,
  Sparkles,
} from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Hands, HAND_CONNECTIONS } from "@mediapipe/hands";
import { Camera as MPCamera } from "@mediapipe/camera_utils";
import { drawConnectors, drawLandmarks } from "@mediapipe/drawing_utils";
import {
  recognizeLetter,
  preprocessStroke,
  getAvailableLetters,
} from "@/lib/letterRecognizer";

const AirDrawing = () => {
  // Camera and detection states
  const [cameraActive, setCameraActive] = useState(false);
  const [isDrawingMode, setIsDrawingMode] = useState(false);
  const [handDetected, setHandDetected] = useState(false);
  const [error, setError] = useState(null);

  // Drawing states
  const [isCurrentlyDrawing, setIsCurrentlyDrawing] = useState(false);
  const [currentStroke, setCurrentStroke] = useState([]);
  const [strokes, setStrokes] = useState([]);
  const [drawingColor, setDrawingColor] = useState("#00FF00");
  const [brushSize, setBrushSize] = useState(4);

  // Recognition states
  const [recognizedLetter, setRecognizedLetter] = useState(null);
  const [confidence, setConfidence] = useState(0);
  const [alternatives, setAlternatives] = useState([]);
  const [translatedText, setTranslatedText] = useState("");
  const [letterHistory, setLetterHistory] = useState([]);

  // Finger state tracking
  const [fingerStates, setFingerStates] = useState({
    indexExtended: false,
    middleExtended: false,
    isDrawGesture: false,
  });

  // Refs
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const drawingCanvasRef = useRef(null);
  const handsRef = useRef(null);
  const cameraRef = useRef(null);
  const currentStrokeRef = useRef([]);
  const lastPointRef = useRef(null);
  const drawingTimeoutRef = useRef(null);
  const wasDrawingRef = useRef(false);

  // Color options
  const colorOptions = [
    "#00FF00", // Green
    "#FF0000", // Red
    "#0066FF", // Blue
    "#FFFF00", // Yellow
    "#FF00FF", // Magenta
    "#00FFFF", // Cyan
    "#FFFFFF", // White
    "#FFA500", // Orange
  ];

  /**
   * Initialize MediaPipe Hands
   */
  const initializeHands = useCallback(() => {
    const hands = new Hands({
      locateFile: (file) => {
        return `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`;
      },
    });

    hands.setOptions({
      maxNumHands: 1,
      modelComplexity: 1,
      minDetectionConfidence: 0.7,
      minTrackingConfidence: 0.6,
    });

    hands.onResults(onHandResults);
    handsRef.current = hands;
  }, []);

  /**
   * Check if finger is extended
   */
  const isFingerExtended = (landmarks, fingerTip, fingerPip, fingerMcp) => {
    const tipY = landmarks[fingerTip].y;
    const pipY = landmarks[fingerPip].y;
    return tipY < pipY;
  };

  /**
   * Detect drawing gesture (index finger extended, others curled)
   */
  const detectDrawingGesture = (landmarks) => {
    // Finger tip indices: thumb=4, index=8, middle=12, ring=16, pinky=20
    // PIP indices: thumb=3, index=6, middle=10, ring=14, pinky=18

    const indexExtended = isFingerExtended(landmarks, 8, 6, 5);
    const middleExtended = isFingerExtended(landmarks, 12, 10, 9);
    const ringExtended = isFingerExtended(landmarks, 16, 14, 13);
    const pinkyExtended = isFingerExtended(landmarks, 20, 18, 17);

    // Drawing gesture: only index finger extended
    const isDrawGesture =
      indexExtended && !middleExtended && !ringExtended && !pinkyExtended;

    // Erase gesture: index and middle extended (peace sign)
    const isEraseGesture =
      indexExtended && middleExtended && !ringExtended && !pinkyExtended;

    // Confirm gesture: all fingers extended (open palm)
    const isConfirmGesture =
      indexExtended && middleExtended && ringExtended && pinkyExtended;

    return {
      indexExtended,
      middleExtended,
      isDrawGesture,
      isEraseGesture,
      isConfirmGesture,
    };
  };

  /**
   * Get index fingertip position in canvas coordinates
   */
  const getFingerTipPosition = (landmarks, canvas) => {
    // Index fingertip is landmark 8
    const tip = landmarks[8];
    // Mirror the x coordinate since we mirror the video
    return {
      x: (1 - tip.x) * canvas.width,
      y: tip.y * canvas.height,
    };
  };

  /**
   * Process hand detection results
   */
  const onHandResults = useCallback(
    (results) => {
      const canvas = canvasRef.current;
      const drawingCanvas = drawingCanvasRef.current;
      if (!canvas || !drawingCanvas) return;

      const ctx = canvas.getContext("2d");
      const drawCtx = drawingCanvas.getContext("2d");

      ctx.save();
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Draw camera feed (mirrored)
      ctx.scale(-1, 1);
      ctx.drawImage(
        results.image,
        -canvas.width,
        0,
        canvas.width,
        canvas.height,
      );
      ctx.scale(-1, 1);

      if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
        setHandDetected(true);
        const landmarks = results.multiHandLandmarks[0];

        // Draw hand landmarks with custom colors
        drawConnectors(ctx, landmarks, HAND_CONNECTIONS, {
          color: "#00AAFF",
          lineWidth: 2,
        });
        drawLandmarks(ctx, landmarks, {
          color: "#FF5500",
          lineWidth: 1,
          radius: 3,
        });

        // Detect gesture
        const gesture = detectDrawingGesture(landmarks);
        setFingerStates(gesture);

        // Get fingertip position
        const tipPos = getFingerTipPosition(landmarks, canvas);

        // Draw cursor indicator
        ctx.beginPath();
        ctx.arc(tipPos.x, tipPos.y, brushSize + 4, 0, Math.PI * 2);
        ctx.strokeStyle = gesture.isDrawGesture ? drawingColor : "#888888";
        ctx.lineWidth = 2;
        ctx.stroke();

        if (gesture.isDrawGesture) {
          ctx.beginPath();
          ctx.arc(tipPos.x, tipPos.y, brushSize, 0, Math.PI * 2);
          ctx.fillStyle = drawingColor;
          ctx.fill();
        }

        // Handle drawing mode
        if (isDrawingMode) {
          if (gesture.isDrawGesture) {
            // Drawing with index finger
            if (!wasDrawingRef.current) {
              // Start new stroke
              wasDrawingRef.current = true;
              currentStrokeRef.current = [tipPos];
              setIsCurrentlyDrawing(true);

              // Clear any pending recognition timeout
              if (drawingTimeoutRef.current) {
                clearTimeout(drawingTimeoutRef.current);
              }
            } else {
              // Continue stroke
              const lastPoint = lastPointRef.current;
              if (lastPoint) {
                const dist = Math.sqrt(
                  Math.pow(tipPos.x - lastPoint.x, 2) +
                    Math.pow(tipPos.y - lastPoint.y, 2),
                );

                // Only add point if moved enough (reduce noise)
                if (dist > 3) {
                  currentStrokeRef.current.push(tipPos);
                  setCurrentStroke([...currentStrokeRef.current]);

                  // Draw line on drawing canvas
                  drawCtx.beginPath();
                  drawCtx.moveTo(lastPoint.x, lastPoint.y);
                  drawCtx.lineTo(tipPos.x, tipPos.y);
                  drawCtx.strokeStyle = drawingColor;
                  drawCtx.lineWidth = brushSize;
                  drawCtx.lineCap = "round";
                  drawCtx.lineJoin = "round";
                  drawCtx.stroke();
                }
              }
            }
            lastPointRef.current = tipPos;
          } else {
            // Not in drawing gesture
            if (wasDrawingRef.current && currentStrokeRef.current.length > 5) {
              // Stroke ended, save it and start recognition timer
              const completedStroke = [...currentStrokeRef.current];
              setStrokes((prev) => [...prev, completedStroke]);

              // Set timeout for recognition (wait for potential additional strokes)
              drawingTimeoutRef.current = setTimeout(() => {
                performRecognition(completedStroke);
              }, 1000);
            }

            wasDrawingRef.current = false;
            currentStrokeRef.current = [];
            setCurrentStroke([]);
            setIsCurrentlyDrawing(false);
            lastPointRef.current = null;
          }

          // Handle erase gesture (peace sign)
          if (gesture.isEraseGesture) {
            // Clear last stroke or entire canvas based on duration
            // For simplicity, clear the drawing canvas
            // drawCtx.clearRect(0, 0, drawingCanvas.width, drawingCanvas.height);
            // setStrokes([]);
          }
        }
      } else {
        setHandDetected(false);
        setFingerStates({
          indexExtended: false,
          middleExtended: false,
          isDrawGesture: false,
        });

        // End any active stroke
        if (wasDrawingRef.current && currentStrokeRef.current.length > 5) {
          const completedStroke = [...currentStrokeRef.current];
          setStrokes((prev) => [...prev, completedStroke]);

          drawingTimeoutRef.current = setTimeout(() => {
            performRecognition(completedStroke);
          }, 1000);
        }

        wasDrawingRef.current = false;
        currentStrokeRef.current = [];
        setCurrentStroke([]);
        setIsCurrentlyDrawing(false);
        lastPointRef.current = null;
      }

      ctx.restore();
    },
    [isDrawingMode, drawingColor, brushSize],
  );

  /**
   * Perform letter recognition on the stroke
   */
  const performRecognition = (stroke) => {
    if (!stroke || stroke.length < 10) return;

    // Preprocess and recognize
    const processed = preprocessStroke(stroke);
    const result = recognizeLetter(processed);

    if (result && result.letter && result.confidence > 30) {
      setRecognizedLetter(result.letter);
      setConfidence(result.confidence);
      setAlternatives(result.alternatives || []);

      // Add to history
      const newEntry = {
        id: Date.now(),
        letter: result.letter,
        confidence: result.confidence,
        timestamp: new Date().toLocaleTimeString(),
      };
      setLetterHistory((prev) => [newEntry, ...prev.slice(0, 19)]);
    }
  };

  /**
   * Add recognized letter to text
   */
  const addLetterToText = () => {
    if (recognizedLetter) {
      setTranslatedText((prev) => prev + recognizedLetter);
      clearDrawing();
    }
  };

  /**
   * Add alternative letter to text
   */
  const addAlternativeToText = (letter) => {
    setTranslatedText((prev) => prev + letter);
    clearDrawing();
  };

  /**
   * Clear the drawing canvas
   */
  const clearDrawing = () => {
    const drawingCanvas = drawingCanvasRef.current;
    if (drawingCanvas) {
      const ctx = drawingCanvas.getContext("2d");
      ctx.clearRect(0, 0, drawingCanvas.width, drawingCanvas.height);
    }
    setStrokes([]);
    setCurrentStroke([]);
    currentStrokeRef.current = [];
    setRecognizedLetter(null);
    setConfidence(0);
    setAlternatives([]);

    if (drawingTimeoutRef.current) {
      clearTimeout(drawingTimeoutRef.current);
    }
  };

  /**
   * Start camera
   */
  const startCamera = async () => {
    try {
      if (!handsRef.current) {
        initializeHands();
      }

      const video = videoRef.current;
      const canvas = canvasRef.current;
      const drawingCanvas = drawingCanvasRef.current;

      canvas.width = 640;
      canvas.height = 480;
      drawingCanvas.width = 640;
      drawingCanvas.height = 480;

      const camera = new MPCamera(video, {
        onFrame: async () => {
          if (handsRef.current) {
            await handsRef.current.send({ image: video });
          }
        },
        width: 640,
        height: 480,
      });

      await camera.start();
      cameraRef.current = camera;
      setCameraActive(true);
      setError(null);
    } catch (err) {
      console.error("Camera error:", err);
      setError("Failed to access camera. Please allow camera permissions.");
    }
  };

  /**
   * Stop camera
   */
  const stopCamera = () => {
    if (cameraRef.current) {
      cameraRef.current.stop();
      cameraRef.current = null;
    }
    setCameraActive(false);
    setIsDrawingMode(false);
    setHandDetected(false);
    clearDrawing();
  };

  /**
   * Toggle drawing mode
   */
  const toggleDrawingMode = () => {
    setIsDrawingMode(!isDrawingMode);
    if (isDrawingMode) {
      clearDrawing();
    }
  };

  /**
   * Add space to text
   */
  const addSpace = () => {
    setTranslatedText((prev) => prev + " ");
  };

  /**
   * Backspace
   */
  const backspace = () => {
    setTranslatedText((prev) => prev.slice(0, -1));
  };

  /**
   * Clear all text
   */
  const clearText = () => {
    setTranslatedText("");
    setLetterHistory([]);
  };

  /**
   * Speak text
   */
  const speakText = () => {
    if (translatedText && "speechSynthesis" in window) {
      const utterance = new SpeechSynthesisUtterance(translatedText);
      window.speechSynthesis.speak(utterance);
    }
  };

  /**
   * Save text to file
   */
  const saveText = () => {
    if (!translatedText) return;
    const blob = new Blob([translatedText], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `air-drawing-${Date.now()}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Cleanup
  useEffect(() => {
    return () => {
      stopCamera();
      if (drawingTimeoutRef.current) {
        clearTimeout(drawingTimeoutRef.current);
      }
    };
  }, []);

  // Re-initialize hands when dependencies change
  useEffect(() => {
    if (handsRef.current) {
      handsRef.current.onResults(onHandResults);
    }
  }, [onHandResults]);

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between"
      >
        <div>
          <h1 className="text-3xl font-bold text-gray-900 flex items-center gap-3">
            <Sparkles className="w-8 h-8 text-purple-500" />
            Air Drawing Letter Recognition
          </h1>
          <p className="text-gray-600 mt-1">
            Draw letters in the air with your index finger and get them
            recognized
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <Badge variant={handDetected ? "success" : "secondary"}>
            {handDetected ? "✋ Hand Detected" : "No Hand"}
          </Badge>
          <Badge
            variant={
              fingerStates.isDrawGesture
                ? "success"
                : fingerStates.indexExtended
                  ? "warning"
                  : "secondary"
            }
          >
            {fingerStates.isDrawGesture
              ? "✏️ Drawing"
              : fingerStates.indexExtended
                ? "☝️ Index Up"
                : "✊ Fist"}
          </Badge>
          <Badge variant={isDrawingMode ? "success" : "secondary"}>
            {isDrawingMode ? "● Draw Mode ON" : "○ Draw Mode OFF"}
          </Badge>
        </div>
      </motion.div>

      {/* Instructions */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
        className="bg-gradient-to-r from-purple-50 to-blue-50 border border-purple-200 rounded-lg p-4"
      >
        <h3 className="font-semibold text-purple-800 mb-2">How to Use:</h3>
        <ul className="text-sm text-purple-700 space-y-1">
          <li>
            1. Start the camera and enable <strong>Draw Mode</strong>
          </li>
          <li>
            2. Point with your <strong>index finger only</strong> (curl other
            fingers) to draw
          </li>
          <li>
            3. Draw a letter in the air - the stroke will appear on screen
          </li>
          <li>
            4. Stop drawing (make a fist or open hand) to trigger recognition
          </li>
          <li>5. Click the recognized letter to add it to your text</li>
        </ul>
      </motion.div>

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
          {error}
        </div>
      )}

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Camera Feed */}
        <div className="lg:col-span-2 space-y-4">
          <Card>
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <CardTitle className="text-lg">Camera Feed</CardTitle>
                <div className="flex items-center space-x-2">
                  <Button
                    variant={cameraActive ? "destructive" : "default"}
                    size="sm"
                    onClick={cameraActive ? stopCamera : startCamera}
                  >
                    {cameraActive ? (
                      <>
                        <CameraOff className="w-4 h-4 mr-2" />
                        Stop Camera
                      </>
                    ) : (
                      <>
                        <Camera className="w-4 h-4 mr-2" />
                        Start Camera
                      </>
                    )}
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div
                className="relative bg-gray-900 rounded-lg overflow-hidden"
                style={{ aspectRatio: "4/3" }}
              >
                {/* Hidden video element */}
                <video ref={videoRef} className="hidden" playsInline />

                {/* Main canvas for camera + hand landmarks */}
                <canvas
                  ref={canvasRef}
                  className="absolute inset-0 w-full h-full object-cover"
                  width={640}
                  height={480}
                />

                {/* Drawing canvas overlay */}
                <canvas
                  ref={drawingCanvasRef}
                  className="absolute inset-0 w-full h-full object-cover pointer-events-none"
                  width={640}
                  height={480}
                  style={{ mixBlendMode: "screen" }}
                />

                {!cameraActive && (
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-gray-400 text-center">
                      <CameraOff className="w-16 h-16 mx-auto mb-4" />
                      <p className="text-lg">Camera Disabled</p>
                      <p className="text-sm">Click "Start Camera" to begin</p>
                    </div>
                  </div>
                )}

                {/* Drawing indicator */}
                {isCurrentlyDrawing && (
                  <div className="absolute top-4 left-4 bg-green-500/80 text-white px-3 py-1 rounded-full text-sm font-medium flex items-center gap-2">
                    <span className="w-2 h-2 bg-white rounded-full animate-pulse" />
                    Drawing...
                  </div>
                )}

                {/* Recognition result overlay */}
                {recognizedLetter && (
                  <motion.div
                    initial={{ scale: 0.5, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    className="absolute bottom-4 left-4 bg-black/80 text-white p-4 rounded-xl"
                  >
                    <p className="text-xs text-gray-400 mb-1">Recognized:</p>
                    <button
                      onClick={addLetterToText}
                      className="text-5xl font-bold hover:text-green-400 transition-colors"
                    >
                      {recognizedLetter}
                    </button>
                    <p className="text-sm mt-1">
                      <span
                        className={`${
                          confidence > 70
                            ? "text-green-400"
                            : confidence > 50
                              ? "text-yellow-400"
                              : "text-red-400"
                        }`}
                      >
                        {confidence}% confidence
                      </span>
                    </p>
                    <p className="text-xs text-gray-400 mt-2">
                      Click to add to text
                    </p>
                  </motion.div>
                )}

                {/* Alternatives */}
                {alternatives.length > 0 && (
                  <div className="absolute bottom-4 right-4 bg-black/80 text-white p-3 rounded-xl">
                    <p className="text-xs text-gray-400 mb-2">Alternatives:</p>
                    <div className="flex gap-2">
                      {alternatives.map((alt, idx) => (
                        <button
                          key={idx}
                          onClick={() => addAlternativeToText(alt.letter)}
                          className="w-10 h-10 bg-gray-700 hover:bg-gray-600 rounded-lg flex items-center justify-center text-lg font-bold transition-colors"
                        >
                          {alt.letter}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Controls */}
          <Card>
            <CardContent className="pt-6">
              <div className="flex flex-wrap items-center justify-center gap-4">
                <Button
                  variant={isDrawingMode ? "destructive" : "default"}
                  size="lg"
                  onClick={toggleDrawingMode}
                  disabled={!cameraActive}
                >
                  {isDrawingMode ? (
                    <>
                      <Square className="w-5 h-5 mr-2" />
                      Stop Drawing Mode
                    </>
                  ) : (
                    <>
                      <PenTool className="w-5 h-5 mr-2" />
                      Start Drawing Mode
                    </>
                  )}
                </Button>

                <Button
                  variant="outline"
                  size="lg"
                  onClick={clearDrawing}
                  disabled={!cameraActive}
                >
                  <Eraser className="w-5 h-5 mr-2" />
                  Clear Drawing
                </Button>

                <Button
                  variant="outline"
                  size="lg"
                  onClick={() =>
                    currentStrokeRef.current.length > 0 &&
                    performRecognition(currentStrokeRef.current)
                  }
                  disabled={!cameraActive || strokes.length === 0}
                >
                  <RotateCcw className="w-5 h-5 mr-2" />
                  Re-recognize
                </Button>
              </div>

              {/* Color Picker */}
              <div className="mt-6">
                <p className="text-sm text-gray-600 mb-2 text-center">
                  Drawing Color:
                </p>
                <div className="flex justify-center gap-2">
                  {colorOptions.map((color) => (
                    <button
                      key={color}
                      onClick={() => setDrawingColor(color)}
                      className={`w-8 h-8 rounded-full border-2 transition-transform hover:scale-110 ${
                        drawingColor === color
                          ? "border-gray-800 scale-110"
                          : "border-gray-300"
                      }`}
                      style={{ backgroundColor: color }}
                    />
                  ))}
                </div>
              </div>

              {/* Brush Size */}
              <div className="mt-4">
                <p className="text-sm text-gray-600 mb-2 text-center">
                  Brush Size: {brushSize}px
                </p>
                <input
                  type="range"
                  min="2"
                  max="10"
                  value={brushSize}
                  onChange={(e) => setBrushSize(parseInt(e.target.value))}
                  className="w-full max-w-xs mx-auto block"
                />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Sidebar */}
        <div className="space-y-4">
          {/* Current Recognition */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-lg">Detected Letter</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex items-center justify-center">
                <motion.div
                  key={recognizedLetter}
                  initial={{ scale: 0.8 }}
                  animate={{ scale: 1 }}
                  className="w-32 h-32 bg-gradient-to-br from-purple-500 to-blue-600 rounded-xl flex items-center justify-center shadow-lg cursor-pointer hover:shadow-xl transition-shadow"
                  onClick={addLetterToText}
                >
                  <span className="text-7xl font-bold text-white">
                    {recognizedLetter || "?"}
                  </span>
                </motion.div>
              </div>
              {confidence > 0 && (
                <div className="mt-4 text-center">
                  <div className="w-full bg-gray-200 rounded-full h-2 mb-2">
                    <div
                      className={`h-2 rounded-full transition-all duration-300 ${
                        confidence > 70
                          ? "bg-green-500"
                          : confidence > 50
                            ? "bg-yellow-500"
                            : "bg-red-500"
                      }`}
                      style={{ width: `${confidence}%` }}
                    />
                  </div>
                  <span className="text-sm text-gray-600">
                    Confidence: {confidence}%
                  </span>
                </div>
              )}
              {recognizedLetter && (
                <Button
                  variant="default"
                  className="w-full mt-4"
                  onClick={addLetterToText}
                >
                  Add "{recognizedLetter}" to Text
                </Button>
              )}
            </CardContent>
          </Card>

          {/* Text Output */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-lg">Text Output</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="min-h-[120px] p-4 bg-gray-900 rounded-lg border-2 border-gray-700 font-mono">
                  <p className="text-green-400 text-xl tracking-wider break-all">
                    {translatedText || (
                      <span className="text-gray-500 italic text-base">
                        Draw letters to write...
                      </span>
                    )}
                    <span className="animate-pulse text-green-300">|</span>
                  </p>
                </div>

                {/* Text Controls */}
                <div className="grid grid-cols-3 gap-2">
                  <Button variant="outline" size="sm" onClick={addSpace}>
                    Space
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={backspace}
                    disabled={!translatedText}
                  >
                    ← Delete
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={clearText}
                    disabled={!translatedText}
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>

                {/* Actions */}
                <div className="flex space-x-2">
                  <Button
                    variant="default"
                    size="sm"
                    onClick={speakText}
                    disabled={!translatedText}
                    className="flex-1"
                  >
                    <Volume2 className="w-4 h-4 mr-2" />
                    Speak
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={saveText}
                    disabled={!translatedText}
                    className="flex-1"
                  >
                    <Download className="w-4 h-4 mr-2" />
                    Save
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Letter History */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-lg">Letter History</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {letterHistory.map((entry) => (
                  <div
                    key={entry.id}
                    className="flex items-center justify-between p-2 bg-gray-50 rounded-lg"
                  >
                    <div className="flex items-center space-x-3">
                      <div className="w-8 h-8 bg-purple-100 rounded flex items-center justify-center">
                        <span className="font-bold text-purple-600">
                          {entry.letter}
                        </span>
                      </div>
                      <span className="text-xs text-gray-500">
                        {entry.timestamp}
                      </span>
                    </div>
                    <Badge
                      variant={
                        entry.confidence > 70
                          ? "success"
                          : entry.confidence > 50
                            ? "warning"
                            : "destructive"
                      }
                      className="text-xs"
                    >
                      {entry.confidence}%
                    </Badge>
                  </div>
                ))}
                {letterHistory.length === 0 && (
                  <p className="text-center text-gray-500 py-4 text-sm">
                    No letters recognized yet
                  </p>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Available Letters */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-lg">Available Letters</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex flex-wrap gap-1">
                {getAvailableLetters().map((letter) => (
                  <span
                    key={letter}
                    className="w-7 h-7 bg-gray-100 rounded flex items-center justify-center text-sm font-medium text-gray-700"
                  >
                    {letter}
                  </span>
                ))}
              </div>
              <p className="text-xs text-gray-500 mt-2 text-center">
                All 26 letters A-Z are supported
              </p>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default AirDrawing;
