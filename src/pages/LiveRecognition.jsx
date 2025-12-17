import React, { useState, useRef, useEffect } from "react";
import { motion } from "framer-motion";
import {
  Camera,
  CameraOff,
  Play,
  Square,
  Volume2,
  Download,
  Trash2,
} from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Hands, HAND_CONNECTIONS } from "@mediapipe/hands";
import { Camera as MPCamera } from "@mediapipe/camera_utils";
import { drawConnectors, drawLandmarks } from "@mediapipe/drawing_utils";

/**
 * ASL Alphabet finger configurations
 * Each letter is defined by which fingers are extended
 * [thumb, index, middle, ring, pinky]
 */
const ASL_LETTERS = {
  A: { fingers: [false, false, false, false, false], thumb: "across" },
  B: { fingers: [false, true, true, true, true], thumb: "across" },
  C: { fingers: [false, false, false, false, false], shape: "curve" },
  D: { fingers: [false, true, false, false, false], thumb: "touch-middle" },
  E: { fingers: [false, false, false, false, false], thumb: "across-fingers" },
  F: { fingers: [false, false, true, true, true], thumb: "touch-index" },
  G: { fingers: [true, true, false, false, false], horizontal: true },
  H: { fingers: [false, true, true, false, false], horizontal: true },
  I: { fingers: [false, false, false, false, true], thumb: "across" },
  J: { fingers: [false, false, false, false, true], motion: "j-curve" },
  K: { fingers: [true, true, true, false, false], thumb: "between" },
  L: { fingers: [true, true, false, false, false], shape: "L" },
  M: { fingers: [false, false, false, false, false], thumb: "under-three" },
  N: { fingers: [false, false, false, false, false], thumb: "under-two" },
  O: { fingers: [false, false, false, false, false], shape: "O" },
  P: { fingers: [true, true, true, false, false], pointing: "down" },
  Q: { fingers: [true, true, false, false, false], pointing: "down" },
  R: { fingers: [false, true, true, false, false], crossed: true },
  S: { fingers: [false, false, false, false, false], thumb: "over-fist" },
  T: { fingers: [false, false, false, false, false], thumb: "between-index" },
  U: { fingers: [false, true, true, false, false], together: true },
  V: { fingers: [false, true, true, false, false], spread: true },
  W: { fingers: [false, true, true, true, false], spread: true },
  X: { fingers: [false, true, false, false, false], bent: true },
  Y: { fingers: [true, false, false, false, true], spread: true },
  Z: { fingers: [false, true, false, false, false], motion: "z-shape" },
};

const LiveRecognition = () => {
  const [cameraActive, setCameraActive] = useState(false);
  const [isRecognizing, setIsRecognizing] = useState(false);
  const [currentLetter, setCurrentLetter] = useState("");
  const [confidence, setConfidence] = useState(0);
  const [translatedText, setTranslatedText] = useState("");
  const [error, setError] = useState(null);
  const [handDetected, setHandDetected] = useState(false);
  const [gestureHistory, setGestureHistory] = useState([]);
  const [lastAddedLetter, setLastAddedLetter] = useState("");
  const [letterHoldCount, setLetterHoldCount] = useState(0);

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const handsRef = useRef(null);
  const cameraRef = useRef(null);
  const lastLetterRef = useRef("");
  const holdCountRef = useRef(0);

  /**
   * Initialize MediaPipe Hands
   */
  const initializeHands = () => {
    const hands = new Hands({
      locateFile: (file) => {
        return `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`;
      },
    });

    hands.setOptions({
      maxNumHands: 1,
      modelComplexity: 1,
      minDetectionConfidence: 0.7,
      minTrackingConfidence: 0.5,
    });

    hands.onResults(onHandResults);
    handsRef.current = hands;
  };

  /**
   * Process hand detection results
   */
  const onHandResults = (results) => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    ctx.save();
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw camera feed (mirrored)
    ctx.scale(-1, 1);
    ctx.drawImage(results.image, -canvas.width, 0, canvas.width, canvas.height);
    ctx.scale(-1, 1);

    if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
      setHandDetected(true);
      const landmarks = results.multiHandLandmarks[0];

      // Draw hand landmarks
      drawConnectors(ctx, landmarks, HAND_CONNECTIONS, {
        color: "#00FF00",
        lineWidth: 3,
      });
      drawLandmarks(ctx, landmarks, {
        color: "#FF0000",
        lineWidth: 2,
        radius: 4,
      });

      // Recognize the letter
      if (isRecognizing) {
        const recognized = recognizeLetter(landmarks);
        if (recognized) {
          setCurrentLetter(recognized.letter);
          setConfidence(recognized.confidence);

          // Add letter to text if held for enough frames
          if (recognized.letter === lastLetterRef.current) {
            holdCountRef.current += 1;
            setLetterHoldCount(holdCountRef.current);

            // Add letter after holding for ~1 second (30 frames)
            if (
              holdCountRef.current === 30 &&
              recognized.letter !== lastAddedLetter
            ) {
              setTranslatedText((prev) => prev + recognized.letter);
              setLastAddedLetter(recognized.letter);

              // Add to history
              const newEntry = {
                id: Date.now(),
                gesture: recognized.letter,
                confidence: Math.round(recognized.confidence),
                timestamp: new Date().toLocaleTimeString(),
              };
              setGestureHistory((prev) => [newEntry, ...prev.slice(0, 19)]);
            }
          } else {
            lastLetterRef.current = recognized.letter;
            holdCountRef.current = 0;
            setLetterHoldCount(0);
          }
        }
      }
    } else {
      setHandDetected(false);
      setCurrentLetter("");
      setConfidence(0);
      holdCountRef.current = 0;
      setLetterHoldCount(0);
      lastLetterRef.current = "";
    }

    ctx.restore();
  };

  /**
   * Recognize ASL letter from hand landmarks
   */
  const recognizeLetter = (landmarks) => {
    // Get finger states
    const fingerStates = getFingerStates(landmarks);
    const { extended, positions } = fingerStates;

    // Count extended fingers
    const extendedCount = extended.filter(Boolean).length;

    // Letter recognition based on finger configurations
    let letter = "";
    let conf = 0;

    // A - Fist with thumb beside
    if (extendedCount === 0 && positions.thumbSide) {
      letter = "A";
      conf = 85;
    }
    // B - All fingers up, thumb across
    else if (
      extended[1] &&
      extended[2] &&
      extended[3] &&
      extended[4] &&
      !extended[0]
    ) {
      letter = "B";
      conf = 90;
    }
    // C - Curved hand (all fingers partially bent in curve)
    else if (extendedCount === 0 && positions.curved) {
      letter = "C";
      conf = 75;
    }
    // D - Index up, others closed, thumb touches middle
    else if (extended[1] && !extended[2] && !extended[3] && !extended[4]) {
      letter = "D";
      conf = 85;
    }
    // E - All fingers bent down
    else if (extendedCount === 0 && positions.fingersDown) {
      letter = "E";
      conf = 75;
    }
    // F - Index and thumb touch, other fingers up
    else if (
      !extended[1] &&
      extended[2] &&
      extended[3] &&
      extended[4] &&
      positions.thumbIndexTouch
    ) {
      letter = "F";
      conf = 80;
    }
    // G - Index pointing sideways, thumb out
    else if (
      extended[0] &&
      extended[1] &&
      !extended[2] &&
      !extended[3] &&
      !extended[4] &&
      positions.horizontal
    ) {
      letter = "G";
      conf = 75;
    }
    // H - Index and middle pointing sideways
    else if (
      extended[1] &&
      extended[2] &&
      !extended[3] &&
      !extended[4] &&
      positions.horizontal
    ) {
      letter = "H";
      conf = 75;
    }
    // I - Pinky up only
    else if (
      !extended[0] &&
      !extended[1] &&
      !extended[2] &&
      !extended[3] &&
      extended[4]
    ) {
      letter = "I";
      conf = 90;
    }
    // K - Index and middle up, spread, thumb between
    else if (
      extended[1] &&
      extended[2] &&
      !extended[3] &&
      !extended[4] &&
      positions.spread
    ) {
      letter = "K";
      conf = 80;
    }
    // L - L shape (thumb and index extended at 90 degrees)
    else if (
      extended[0] &&
      extended[1] &&
      !extended[2] &&
      !extended[3] &&
      !extended[4] &&
      positions.lShape
    ) {
      letter = "L";
      conf = 90;
    }
    // O - All fingers touch thumb in circle
    else if (extendedCount === 0 && positions.oShape) {
      letter = "O";
      conf = 80;
    }
    // R - Index and middle crossed
    else if (
      extended[1] &&
      extended[2] &&
      !extended[3] &&
      !extended[4] &&
      positions.crossed
    ) {
      letter = "R";
      conf = 75;
    }
    // S - Fist with thumb over fingers
    else if (extendedCount === 0 && positions.thumbOver) {
      letter = "S";
      conf = 80;
    }
    // U - Index and middle up together
    else if (
      extended[1] &&
      extended[2] &&
      !extended[3] &&
      !extended[4] &&
      positions.together
    ) {
      letter = "U";
      conf = 85;
    }
    // V - Index and middle up, spread (peace sign)
    else if (
      extended[1] &&
      extended[2] &&
      !extended[3] &&
      !extended[4] &&
      positions.spread
    ) {
      letter = "V";
      conf = 90;
    }
    // W - Index, middle, ring up and spread
    else if (extended[1] && extended[2] && extended[3] && !extended[4]) {
      letter = "W";
      conf = 85;
    }
    // Y - Thumb and pinky out
    else if (
      extended[0] &&
      !extended[1] &&
      !extended[2] &&
      !extended[3] &&
      extended[4]
    ) {
      letter = "Y";
      conf = 90;
    }
    // 5/Open hand - All fingers spread
    else if (extendedCount === 5) {
      letter = "5";
      conf = 85;
    }

    if (letter) {
      return { letter, confidence: conf };
    }

    return null;
  };

  /**
   * Analyze finger states from landmarks
   */
  const getFingerStates = (landmarks) => {
    // Landmark indices
    // Thumb: 1-4, Index: 5-8, Middle: 9-12, Ring: 13-16, Pinky: 17-20
    // Tips: 4, 8, 12, 16, 20
    // PIPs (middle joints): 3, 6, 10, 14, 18

    const tips = [4, 8, 12, 16, 20];
    const pips = [3, 6, 10, 14, 18];
    const mcps = [2, 5, 9, 13, 17];

    const extended = [];

    // Check thumb (compare x position since thumb moves horizontally)
    const thumbExtended = landmarks[4].x < landmarks[3].x;
    extended.push(thumbExtended);

    // Check other fingers (compare y position - lower y means higher on screen)
    for (let i = 1; i < 5; i++) {
      const tipY = landmarks[tips[i]].y;
      const pipY = landmarks[pips[i]].y;
      extended.push(tipY < pipY);
    }

    // Calculate additional positions
    const positions = {
      // Thumb position checks
      thumbSide: landmarks[4].x < landmarks[5].x,
      thumbOver: landmarks[4].y < landmarks[5].y && !extended[0],
      thumbIndexTouch: distance(landmarks[4], landmarks[8]) < 0.05,

      // Finger arrangement checks
      spread: distance(landmarks[8], landmarks[12]) > 0.06,
      together: distance(landmarks[8], landmarks[12]) < 0.04,
      crossed: landmarks[8].x > landmarks[12].x,
      horizontal: Math.abs(landmarks[8].y - landmarks[5].y) < 0.1,

      // Hand shape checks
      lShape:
        Math.abs(landmarks[4].y - landmarks[8].y) > 0.1 &&
        extended[0] &&
        extended[1],
      curved: !extended[1] && landmarks[8].y > landmarks[6].y,
      oShape: distance(landmarks[4], landmarks[8]) < 0.06 && !extended[1],
      fingersDown: landmarks[8].y > landmarks[6].y,
    };

    return { extended, positions };
  };

  /**
   * Calculate distance between two landmarks
   */
  const distance = (a, b) => {
    return Math.sqrt(Math.pow(a.x - b.x, 2) + Math.pow(a.y - b.y, 2));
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

      canvas.width = 640;
      canvas.height = 480;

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
    setIsRecognizing(false);
    setHandDetected(false);
    setCurrentLetter("");
    setConfidence(0);
  };

  /**
   * Toggle recognition
   */
  const toggleRecognition = () => {
    setIsRecognizing(!isRecognizing);
    if (isRecognizing) {
      holdCountRef.current = 0;
      lastLetterRef.current = "";
      setLetterHoldCount(0);
    }
  };

  /**
   * Add space
   */
  const addSpace = () => {
    setTranslatedText((prev) => prev + " ");
    setLastAddedLetter(" ");
  };

  /**
   * Backspace
   */
  const backspace = () => {
    setTranslatedText((prev) => prev.slice(0, -1));
  };

  /**
   * Clear text
   */
  const clearText = () => {
    setTranslatedText("");
    setGestureHistory([]);
    setLastAddedLetter("");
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
   * Save text
   */
  const saveText = () => {
    if (!translatedText) return;
    const blob = new Blob([translatedText], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `sign-language-${Date.now()}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Cleanup
  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between"
      >
        <div>
          <h1 className="text-3xl font-bold text-gray-900">
            ASL Letter Recognition
          </h1>
          <p className="text-gray-600 mt-1">
            Show ASL hand signs to recognize letters
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <Badge variant={handDetected ? "success" : "secondary"}>
            {handDetected ? "✋ Hand Detected" : "No Hand"}
          </Badge>
          <Badge variant={isRecognizing ? "success" : "secondary"}>
            {isRecognizing ? "● Recognizing" : "○ Standby"}
          </Badge>
        </div>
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
            </CardHeader>
            <CardContent>
              <div
                className="relative bg-gray-900 rounded-lg overflow-hidden"
                style={{ aspectRatio: "4/3" }}
              >
                {/* Hidden video element */}
                <video ref={videoRef} className="hidden" playsInline />

                {/* Canvas for display */}
                <canvas
                  ref={canvasRef}
                  className="w-full h-full object-cover"
                  width={640}
                  height={480}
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

                {/* Hold progress indicator */}
                {isRecognizing && currentLetter && (
                  <div className="absolute bottom-4 left-4 bg-black/70 text-white px-4 py-2 rounded-lg">
                    <p className="text-3xl font-bold">{currentLetter}</p>
                    <p className="text-sm opacity-75">
                      {Math.round(confidence)}% confidence
                    </p>
                    <div className="mt-2 w-full bg-gray-700 rounded-full h-2">
                      <div
                        className="bg-green-500 h-2 rounded-full transition-all"
                        style={{
                          width: `${Math.min((letterHoldCount / 30) * 100, 100)}%`,
                        }}
                      />
                    </div>
                    <p className="text-xs mt-1 opacity-60">
                      Hold to add letter
                    </p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Controls */}
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-center space-x-4">
                <Button
                  variant={isRecognizing ? "destructive" : "default"}
                  size="lg"
                  onClick={toggleRecognition}
                  disabled={!cameraActive}
                >
                  {isRecognizing ? (
                    <>
                      <Square className="w-5 h-5 mr-2" />
                      Stop Recognition
                    </>
                  ) : (
                    <>
                      <Play className="w-5 h-5 mr-2" />
                      Start Recognition
                    </>
                  )}
                </Button>
              </div>
              <p className="text-center text-sm text-gray-500 mt-4">
                Hold a hand sign steady for ~1 second to add the letter
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Sidebar */}
        <div className="space-y-4">
          {/* Current Letter */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-lg">Detected Letter</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex items-center justify-center">
                <div className="w-28 h-28 bg-gradient-to-br from-blue-500 to-purple-600 rounded-xl flex items-center justify-center">
                  <span className="text-6xl font-bold text-white">
                    {currentLetter || "?"}
                  </span>
                </div>
              </div>
              {confidence > 0 && (
                <div className="mt-3 text-center">
                  <span className="text-sm text-gray-500">Confidence: </span>
                  <span
                    className={`text-sm font-semibold ${
                      confidence > 80
                        ? "text-green-600"
                        : confidence > 60
                          ? "text-yellow-600"
                          : "text-red-600"
                    }`}
                  >
                    {Math.round(confidence)}%
                  </span>
                </div>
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
                <div className="min-h-[100px] p-4 bg-gray-900 rounded-lg border-2 border-gray-700 font-mono">
                  <p className="text-green-400 text-lg tracking-wider break-all">
                    {translatedText || (
                      <span className="text-gray-500 italic">
                        Sign letters to write...
                      </span>
                    )}
                    <span className="animate-pulse">|</span>
                  </p>
                </div>

                {/* Controls */}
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

          {/* History */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-lg">Letter History</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {gestureHistory.map((entry) => (
                  <div
                    key={entry.id}
                    className="flex items-center justify-between p-2 bg-gray-50 rounded-lg"
                  >
                    <div className="flex items-center space-x-3">
                      <div className="w-8 h-8 bg-blue-100 rounded flex items-center justify-center">
                        <span className="font-bold text-blue-600">
                          {entry.gesture}
                        </span>
                      </div>
                      <span className="text-xs text-gray-500">
                        {entry.timestamp}
                      </span>
                    </div>
                    <Badge
                      variant={
                        entry.confidence > 80
                          ? "success"
                          : entry.confidence > 60
                            ? "warning"
                            : "destructive"
                      }
                      className="text-xs"
                    >
                      {entry.confidence}%
                    </Badge>
                  </div>
                ))}
                {gestureHistory.length === 0 && (
                  <p className="text-center text-gray-500 py-4 text-sm">
                    No letters recognized yet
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
