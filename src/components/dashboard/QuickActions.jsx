import React from 'react'
import { motion } from 'framer-motion'
import { Camera, Play, BookOpen, Upload, Mic, Settings } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'

/**
 * Quick Actions component for common user tasks
 * Provides easy access to frequently used features
 */
const QuickActions = () => {
  // Array of quick action items with their properties
  const actions = [
    {
      id: 1,
      title: 'Start Live Recognition',
      description: 'Begin real-time gesture detection',
      icon: Camera,
      color: 'bg-blue-500 hover:bg-blue-600',
      action: () => console.log('Start live recognition')
    },
    {
      id: 2,
      title: 'Demo & Test',
      description: 'Try sample gestures',
      icon: Play,
      color: 'bg-green-500 hover:bg-green-600',
      action: () => console.log('Open demo')
    },
    {
      id: 3,
      title: 'Gesture Library',
      description: 'Browse all gestures',
      icon: BookOpen,
      color: 'bg-purple-500 hover:bg-purple-600',
      action: () => console.log('Open library')
    },
    {
      id: 4,
      title: 'Upload Video',
      description: 'Analyze recorded gestures',
      icon: Upload,
      color: 'bg-orange-500 hover:bg-orange-600',
      action: () => console.log('Upload video')
    },
    {
      id: 5,
      title: 'Voice Synthesis',
      description: 'Text-to-speech settings',
      icon: Mic,
      color: 'bg-indigo-500 hover:bg-indigo-600',
      action: () => console.log('Voice synthesis')
    },
    {
      id: 6,
      title: 'Model Settings',
      description: 'Configure AI parameters',
      icon: Settings,
      color: 'bg-gray-500 hover:bg-gray-600',
      action: () => console.log('Model settings')
    }
  ]

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg font-semibold text-gray-800">
          Quick Actions
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {actions.map((action, index) => {
            const Icon = action.icon
            return (
              <motion.div
                key={action.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1, duration: 0.3 }}
              >
                <Button
                  variant="outline"
                  className="h-auto p-4 flex flex-col items-center space-y-2 text-left hover:shadow-md transition-all group"
                  onClick={action.action}
                >
                  <div className={`w-10 h-10 rounded-lg ${action.color} flex items-center justify-center transition-colors`}>
                    <Icon className="w-5 h-5 text-white" />
                  </div>
                  <div className="text-center">
                    <div className="font-medium text-sm text-gray-800 group-hover:text-gray-900">
                      {action.title}
                    </div>
                    <div className="text-xs text-gray-500 mt-1">
                      {action.description}
                    </div>
                  </div>
                </Button>
              </motion.div>
            )
          })}
        </div>
      </CardContent>
    </Card>
  )
}

export default QuickActions
