import React, { useState } from 'react'
import { motion } from 'framer-motion'
import { Brain, Upload, Download, Play, Pause, Settings, BarChart3, Database, Cpu } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'

/**
 * AI Training Page Component
 * Manage AI model training, datasets, and performance monitoring
 */
const AITraining = () => {
  const [trainingStatus, setTrainingStatus] = useState('idle') // idle, training, paused, completed
  const [selectedModel, setSelectedModel] = useState('cnn-v2')

  // Model configurations
  const models = [
    {
      id: 'cnn-v1',
      name: 'CNN Model v1.0',
      type: 'Convolutional Neural Network',
      accuracy: 89.4,
      lastTrained: '2024-10-10',
      status: 'deprecated',
      size: '45MB',
      gestures: 120
    },
    {
      id: 'cnn-v2',
      name: 'CNN Model v2.0',
      type: 'Enhanced CNN',
      accuracy: 94.2,
      lastTrained: '2024-10-15',
      status: 'active',
      size: '67MB',
      gestures: 150
    },
    {
      id: 'transformer',
      name: 'Transformer Model',
      type: 'Vision Transformer',
      accuracy: 96.8,
      lastTrained: '2024-10-14',
      status: 'experimental',
      size: '120MB',
      gestures: 180
    }
  ]

  // Training datasets
  const datasets = [
    {
      id: 'asl-basic',
      name: 'ASL Basic Gestures',
      samples: 12450,
      gestures: 50,
      quality: 'High',
      lastUpdated: '2024-10-15',
      size: '2.1GB'
    },
    {
      id: 'asl-extended',
      name: 'ASL Extended Dataset',
      samples: 28900,
      gestures: 150,
      quality: 'High',
      lastUpdated: '2024-10-12',
      size: '5.4GB'
    },
    {
      id: 'community-contrib',
      name: 'Community Contributions',
      samples: 8750,
      gestures: 75,
      quality: 'Medium',
      lastUpdated: '2024-10-14',
      size: '1.8GB'
    }
  ]

  // Training metrics
  const trainingMetrics = {
    currentEpoch: 15,
    totalEpochs: 50,
    trainLoss: 0.23,
    valLoss: 0.28,
    trainAccuracy: 94.1,
    valAccuracy: 92.8,
    learningRate: 0.001,
    batchSize: 32,
    estimatedTimeRemaining: '2h 15m'
  }

  const currentModel = models.find(m => m.id === selectedModel)

  const startTraining = () => {
    setTrainingStatus('training')
  }

  const pauseTraining = () => {
    setTrainingStatus('paused')
  }

  const stopTraining = () => {
    setTrainingStatus('idle')
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'active': return 'success'
      case 'experimental': return 'warning'
      case 'deprecated': return 'secondary'
      default: return 'outline'
    }
  }

  const getQualityColor = (quality) => {
    switch (quality) {
      case 'High': return 'success'
      case 'Medium': return 'warning'
      case 'Low': return 'destructive'
      default: return 'secondary'
    }
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-col space-y-2 md:flex-row md:items-center md:justify-between md:space-y-0"
      >
        <div>
          <h1 className="text-3xl font-bold text-gray-900 flex items-center space-x-2">
            <Brain className="w-8 h-8 text-blue-600" />
            <span>AI Training</span>
            <Badge variant="warning" className="ml-2">Beta</Badge>
          </h1>
          <p className="text-gray-600">Manage AI models, datasets, and training processes</p>
        </div>
        <div className="flex space-x-2">
          <Button variant="outline">
            <Upload className="w-4 h-4 mr-2" />
            Upload Dataset
          </Button>
          <Button variant="outline">
            <Download className="w-4 h-4 mr-2" />
            Export Model
          </Button>
        </div>
      </motion.div>

      {/* Training Status */}
      {trainingStatus === 'training' && (
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
        >
          <Card className="border-blue-200 bg-blue-50">
            <CardContent className="pt-6">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center space-x-3">
                  <div className="w-3 h-3 bg-blue-500 rounded-full animate-pulse" />
                  <h3 className="text-lg font-semibold text-blue-900">Training in Progress</h3>
                </div>
                <div className="flex space-x-2">
                  <Button size="sm" variant="outline" onClick={pauseTraining}>
                    <Pause className="w-4 h-4 mr-2" />
                    Pause
                  </Button>
                  <Button size="sm" variant="destructive" onClick={stopTraining}>
                    Stop
                  </Button>
                </div>
              </div>
              
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                <div>
                  <p className="text-sm text-blue-700">Epoch</p>
                  <p className="text-lg font-semibold text-blue-900">
                    {trainingMetrics.currentEpoch}/{trainingMetrics.totalEpochs}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-blue-700">Training Accuracy</p>
                  <p className="text-lg font-semibold text-blue-900">{trainingMetrics.trainAccuracy}%</p>
                </div>
                <div>
                  <p className="text-sm text-blue-700">Validation Loss</p>
                  <p className="text-lg font-semibold text-blue-900">{trainingMetrics.valLoss}</p>
                </div>
                <div>
                  <p className="text-sm text-blue-700">Time Remaining</p>
                  <p className="text-lg font-semibold text-blue-900">{trainingMetrics.estimatedTimeRemaining}</p>
                </div>
              </div>

              <div className="space-y-2">
                <div className="flex justify-between text-sm text-blue-700">
                  <span>Training Progress</span>
                  <span>{Math.round((trainingMetrics.currentEpoch / trainingMetrics.totalEpochs) * 100)}%</span>
                </div>
                <div className="w-full bg-blue-200 rounded-full h-2">
                  <div 
                    className="bg-blue-600 h-2 rounded-full transition-all duration-500"
                    style={{ width: `${(trainingMetrics.currentEpoch / trainingMetrics.totalEpochs) * 100}%` }}
                  />
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Model Management */}
        <div className="lg:col-span-2 space-y-6">
          {/* Available Models */}
          <Card>
            <CardHeader>
              <CardTitle>AI Models</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {models.map((model) => (
                  <motion.div
                    key={model.id}
                    whileHover={{ scale: 1.01 }}
                    className={`p-4 border-2 rounded-lg cursor-pointer transition-all ${
                      selectedModel === model.id
                        ? 'border-blue-500 bg-blue-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                    onClick={() => setSelectedModel(model.id)}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center space-x-2 mb-2">
                          <h3 className="font-semibold text-gray-900">{model.name}</h3>
                          <Badge variant={getStatusColor(model.status)}>
                            {model.status}
                          </Badge>
                        </div>
                        <p className="text-sm text-gray-600 mb-3">{model.type}</p>
                        <div className="grid grid-cols-2 gap-4 text-sm">
                          <div>
                            <span className="text-gray-500">Accuracy:</span>
                            <span className="ml-1 font-semibold text-green-600">{model.accuracy}%</span>
                          </div>
                          <div>
                            <span className="text-gray-500">Size:</span>
                            <span className="ml-1 font-semibold">{model.size}</span>
                          </div>
                          <div>
                            <span className="text-gray-500">Gestures:</span>
                            <span className="ml-1 font-semibold">{model.gestures}</span>
                          </div>
                          <div>
                            <span className="text-gray-500">Last Trained:</span>
                            <span className="ml-1 font-semibold">{model.lastTrained}</span>
                          </div>
                        </div>
                      </div>
                      <div className="flex flex-col space-y-2">
                        <Button size="sm" variant="outline">
                          <Settings className="w-4 h-4" />
                        </Button>
                        <Button size="sm" variant="outline">
                          <BarChart3 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Datasets */}
          <Card>
            <CardHeader>
              <CardTitle>Training Datasets</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {datasets.map((dataset, index) => (
                  <motion.div
                    key={dataset.id}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className="p-4 bg-gray-50 rounded-lg"
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center space-x-2 mb-2">
                          <h3 className="font-semibold text-gray-900">{dataset.name}</h3>
                          <Badge variant={getQualityColor(dataset.quality)}>
                            {dataset.quality} Quality
                          </Badge>
                        </div>
                        <div className="grid grid-cols-2 gap-4 text-sm">
                          <div>
                            <span className="text-gray-500">Samples:</span>
                            <span className="ml-1 font-semibold">{dataset.samples.toLocaleString()}</span>
                          </div>
                          <div>
                            <span className="text-gray-500">Gestures:</span>
                            <span className="ml-1 font-semibold">{dataset.gestures}</span>
                          </div>
                          <div>
                            <span className="text-gray-500">Size:</span>
                            <span className="ml-1 font-semibold">{dataset.size}</span>
                          </div>
                          <div>
                            <span className="text-gray-500">Updated:</span>
                            <span className="ml-1 font-semibold">{dataset.lastUpdated}</span>
                          </div>
                        </div>
                      </div>
                      <div className="flex space-x-2">
                        <Button size="sm" variant="outline">
                          <Database className="w-4 h-4" />
                        </Button>
                        <Button size="sm" variant="outline">
                          <Download className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Training Controls & Stats */}
        <div className="space-y-6">
          {/* Training Controls */}
          <Card>
            <CardHeader>
              <CardTitle>Training Controls</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-3">
                <div>
                  <label className="text-sm font-medium text-gray-700">Selected Model</label>
                  <p className="text-sm text-gray-600 mt-1">{currentModel?.name}</p>
                </div>
                
                <div>
                  <label className="text-sm font-medium text-gray-700">Training Dataset</label>
                  <select className="w-full mt-1 p-2 border border-gray-300 rounded-md text-sm">
                    <option>ASL Extended Dataset</option>
                    <option>ASL Basic Gestures</option>
                    <option>Community Contributions</option>
                  </select>
                </div>

                <div>
                  <label className="text-sm font-medium text-gray-700">Epochs</label>
                  <input 
                    type="number" 
                    defaultValue="50" 
                    className="w-full mt-1 p-2 border border-gray-300 rounded-md text-sm"
                  />
                </div>

                <div>
                  <label className="text-sm font-medium text-gray-700">Learning Rate</label>
                  <input 
                    type="number" 
                    step="0.0001"
                    defaultValue="0.001" 
                    className="w-full mt-1 p-2 border border-gray-300 rounded-md text-sm"
                  />
                </div>
              </div>

              <div className="pt-4 border-t">
                <Button
                  onClick={startTraining}
                  disabled={trainingStatus === 'training'}
                  className="w-full mb-2"
                >
                  <Play className="w-4 h-4 mr-2" />
                  {trainingStatus === 'training' ? 'Training...' : 'Start Training'}
                </Button>
                <Button variant="outline" className="w-full">
                  <Settings className="w-4 h-4 mr-2" />
                  Advanced Settings
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Performance Stats */}
          <Card>
            <CardHeader>
              <CardTitle>Performance Overview</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-3">
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Model Accuracy</span>
                  <span className="text-sm font-semibold text-green-600">94.2%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Inference Speed</span>
                  <span className="text-sm font-semibold">120ms</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">GPU Usage</span>
                  <span className="text-sm font-semibold">78%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Memory Usage</span>
                  <span className="text-sm font-semibold">4.2GB</span>
                </div>
              </div>

              <div className="pt-4 border-t">
                <Button variant="outline" className="w-full mb-2">
                  <Cpu className="w-4 h-4 mr-2" />
                  System Resources
                </Button>
                <Button variant="outline" className="w-full">
                  <BarChart3 className="w-4 h-4 mr-2" />
                  Detailed Metrics
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Quick Stats */}
          <Card>
            <CardContent className="pt-6">
              <div className="text-center space-y-4">
                <div>
                  <div className="text-2xl font-bold text-blue-600">3</div>
                  <p className="text-sm text-gray-600">Active Models</p>
                </div>
                <div>
                  <div className="text-2xl font-bold text-green-600">50,100</div>
                  <p className="text-sm text-gray-600">Training Samples</p>
                </div>
                <div>
                  <div className="text-2xl font-bold text-purple-600">24h</div>
                  <p className="text-sm text-gray-600">Total Training Time</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}

export default AITraining
