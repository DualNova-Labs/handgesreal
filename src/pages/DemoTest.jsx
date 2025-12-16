import React, { useState } from 'react'
import { motion } from 'framer-motion'
import { Play, Pause, RotateCcw, Camera, Upload, Download, CheckCircle, AlertTriangle } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'

/**
 * Demo & Test Page Component
 * Interactive demo environment for testing gesture recognition
 */
const DemoTest = () => {
  const [selectedDemo, setSelectedDemo] = useState('basic-gestures')
  const [isRunning, setIsRunning] = useState(false)
  const [currentTest, setCurrentTest] = useState(0)
  const [testResults, setTestResults] = useState([])

  // Demo scenarios
  const demoScenarios = [
    {
      id: 'basic-gestures',
      title: 'Basic Gestures',
      description: 'Test common sign language gestures',
      gestures: ['Hello', 'Thank you', 'Please', 'Yes', 'No'],
      difficulty: 'Easy',
      estimatedTime: '2-3 minutes'
    },
    {
      id: 'conversation',
      title: 'Conversation Flow',
      description: 'Practice a complete conversation',
      gestures: ['Hello', 'How are you?', 'I am fine', 'Thank you', 'Goodbye'],
      difficulty: 'Medium',
      estimatedTime: '5-7 minutes'
    },
    {
      id: 'emergency',
      title: 'Emergency Phrases',
      description: 'Critical communication gestures',
      gestures: ['Help', 'Emergency', 'Call 911', 'I need doctor', 'Stop'],
      difficulty: 'Medium',
      estimatedTime: '3-4 minutes'
    },
    {
      id: 'alphabet',
      title: 'Finger Spelling',
      description: 'Practice alphabet finger spelling',
      gestures: ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J'],
      difficulty: 'Hard',
      estimatedTime: '8-10 minutes'
    }
  ]

  // Sample test results
  const sampleResults = [
    { gesture: 'Hello', attempted: true, recognized: true, confidence: 95, time: 2.3 },
    { gesture: 'Thank you', attempted: true, recognized: true, confidence: 89, time: 3.1 },
    { gesture: 'Please', attempted: true, recognized: false, confidence: 67, time: 4.2 },
    { gesture: 'Yes', attempted: false, recognized: false, confidence: 0, time: 0 },
    { gesture: 'No', attempted: false, recognized: false, confidence: 0, time: 0 }
  ]

  const currentScenario = demoScenarios.find(s => s.id === selectedDemo)

  const startDemo = () => {
    setIsRunning(true)
    setCurrentTest(0)
    setTestResults([])
    // Simulate test progression
    simulateTest()
  }

  const simulateTest = () => {
    // In real implementation, this would integrate with the gesture recognition system
    const interval = setInterval(() => {
      setCurrentTest(prev => {
        const nextTest = prev + 1
        if (nextTest < currentScenario.gestures.length) {
          // Simulate test result
          const result = {
            gesture: currentScenario.gestures[prev],
            attempted: Math.random() > 0.2,
            recognized: Math.random() > 0.3,
            confidence: Math.floor(Math.random() * 40) + 60,
            time: Math.random() * 3 + 1.5
          }
          setTestResults(prevResults => [...prevResults, result])
          return nextTest
        } else {
          setIsRunning(false)
          clearInterval(interval)
          return prev
        }
      })
    }, 3000)

    return () => clearInterval(interval)
  }

  const resetDemo = () => {
    setIsRunning(false)
    setCurrentTest(0)
    setTestResults([])
  }

  const getDifficultyColor = (difficulty) => {
    switch (difficulty) {
      case 'Easy': return 'success'
      case 'Medium': return 'warning'
      case 'Hard': return 'destructive'
      default: return 'secondary'
    }
  }

  const getResultIcon = (result) => {
    if (!result.attempted) return null
    return result.recognized ? 
      <CheckCircle className="w-4 h-4 text-green-500" /> : 
      <AlertTriangle className="w-4 h-4 text-red-500" />
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-col space-y-2"
      >
        <h1 className="text-3xl font-bold text-gray-900">Demo & Test</h1>
        <p className="text-gray-600">
          Practice gesture recognition with guided scenarios and track your progress
        </p>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Demo Selection */}
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Choose Demo Scenario</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {demoScenarios.map((scenario) => (
                <motion.div
                  key={scenario.id}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                >
                  <button
                    onClick={() => setSelectedDemo(scenario.id)}
                    disabled={isRunning}
                    className={`w-full p-4 text-left rounded-lg border-2 transition-all ${
                      selectedDemo === scenario.id
                        ? 'border-blue-500 bg-blue-50'
                        : 'border-gray-200 hover:border-gray-300 bg-white'
                    } ${isRunning ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
                  >
                    <div className="flex items-start justify-between mb-2">
                      <h3 className="font-semibold text-gray-900">{scenario.title}</h3>
                      <Badge variant={getDifficultyColor(scenario.difficulty)} className="text-xs">
                        {scenario.difficulty}
                      </Badge>
                    </div>
                    <p className="text-sm text-gray-600 mb-3">{scenario.description}</p>
                    <div className="flex items-center justify-between text-xs text-gray-500">
                      <span>{scenario.gestures.length} gestures</span>
                      <span>{scenario.estimatedTime}</span>
                    </div>
                  </button>
                </motion.div>
              ))}
            </CardContent>
          </Card>

          {/* Controls */}
          <Card>
            <CardContent className="pt-6">
              <div className="space-y-3">
                <Button
                  onClick={startDemo}
                  disabled={isRunning}
                  className="w-full"
                  size="lg"
                >
                  <Play className="w-4 h-4 mr-2" />
                  Start Demo
                </Button>
                <div className="grid grid-cols-2 gap-2">
                  <Button
                    variant="outline"
                    onClick={resetDemo}
                    className="flex-1"
                  >
                    <RotateCcw className="w-4 h-4 mr-2" />
                    Reset
                  </Button>
                  <Button
                    variant="outline"
                    className="flex-1"
                  >
                    <Upload className="w-4 h-4 mr-2" />
                    Upload
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Main Demo Area */}
        <div className="lg:col-span-2 space-y-4">
          {/* Camera/Demo View */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Demo Area</CardTitle>
                {isRunning && (
                  <Badge variant="destructive" className="flex items-center space-x-1">
                    <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse" />
                    <span>Recording</span>
                  </Badge>
                )}
              </div>
            </CardHeader>
            <CardContent>
              <div className="aspect-video bg-gray-100 rounded-lg flex items-center justify-center mb-4">
                {isRunning ? (
                  <div className="text-center">
                    <div className="w-16 h-16 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full flex items-center justify-center mb-4 mx-auto">
                      <Camera className="w-8 h-8 text-white" />
                    </div>
                    <h3 className="text-lg font-semibold mb-2">
                      Gesture {currentTest + 1}: {currentScenario?.gestures[currentTest]}
                    </h3>
                    <p className="text-gray-600">Perform the gesture in front of the camera</p>
                    <div className="mt-4">
                      <div className="w-32 h-2 bg-gray-200 rounded-full mx-auto">
                        <div 
                          className="h-2 bg-blue-500 rounded-full transition-all duration-300"
                          style={{ width: `${((currentTest + 1) / currentScenario.gestures.length) * 100}%` }}
                        />
                      </div>
                      <p className="text-sm text-gray-500 mt-2">
                        {currentTest + 1} of {currentScenario?.gestures.length}
                      </p>
                    </div>
                  </div>
                ) : (
                  <div className="text-center text-gray-500">
                    <Camera className="w-16 h-16 mx-auto mb-4 opacity-50" />
                    <h3 className="text-lg font-semibold mb-2">Ready to Start</h3>
                    <p>Select a demo scenario and click "Start Demo" to begin</p>
                  </div>
                )}
              </div>

              {/* Current Gesture Instructions */}
              {currentScenario && (
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                  <h4 className="font-semibold text-blue-900 mb-2">
                    {currentScenario.title} - Instructions
                  </h4>
                  <p className="text-blue-800 text-sm mb-3">{currentScenario.description}</p>
                  <div className="flex flex-wrap gap-2">
                    {currentScenario.gestures.map((gesture, index) => (
                      <Badge
                        key={gesture}
                        variant={
                          index < currentTest ? 'success' :
                          index === currentTest ? 'default' : 'outline'
                        }
                        className="text-xs"
                      >
                        {gesture}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Results */}
          {testResults.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Test Results</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {testResults.map((result, index) => (
                    <motion.div
                      key={index}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: index * 0.1 }}
                      className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                    >
                      <div className="flex items-center space-x-3">
                        {getResultIcon(result)}
                        <span className="font-medium">{result.gesture}</span>
                      </div>
                      <div className="flex items-center space-x-4 text-sm">
                        {result.attempted ? (
                          <>
                            <span className={`font-medium ${
                              result.confidence >= 80 ? 'text-green-600' : 
                              result.confidence >= 60 ? 'text-yellow-600' : 'text-red-600'
                            }`}>
                              {result.confidence}%
                            </span>
                            <span className="text-gray-500">{result.time.toFixed(1)}s</span>
                          </>
                        ) : (
                          <span className="text-gray-400">Not attempted</span>
                        )}
                      </div>
                    </motion.div>
                  ))}
                </div>

                {/* Summary */}
                {testResults.length === currentScenario?.gestures.length && (
                  <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg"
                  >
                    <h4 className="font-semibold text-green-900 mb-2">Demo Complete!</h4>
                    <div className="grid grid-cols-3 gap-4 text-center">
                      <div>
                        <div className="text-2xl font-bold text-green-600">
                          {testResults.filter(r => r.recognized).length}
                        </div>
                        <p className="text-sm text-green-700">Recognized</p>
                      </div>
                      <div>
                        <div className="text-2xl font-bold text-blue-600">
                          {Math.round(
                            testResults.reduce((acc, r) => acc + r.confidence, 0) / testResults.length
                          )}%
                        </div>
                        <p className="text-sm text-blue-700">Avg. Confidence</p>
                      </div>
                      <div>
                        <div className="text-2xl font-bold text-purple-600">
                          {testResults.reduce((acc, r) => acc + r.time, 0).toFixed(1)}s
                        </div>
                        <p className="text-sm text-purple-700">Total Time</p>
                      </div>
                    </div>
                    <div className="mt-4 flex space-x-2">
                      <Button variant="outline" size="sm" onClick={resetDemo}>
                        Try Again
                      </Button>
                      <Button variant="outline" size="sm">
                        <Download className="w-4 h-4 mr-2" />
                        Export Results
                      </Button>
                    </div>
                  </motion.div>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}

export default DemoTest
