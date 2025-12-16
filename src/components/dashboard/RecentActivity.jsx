import React from 'react'
import { motion } from 'framer-motion'
import { Clock, CheckCircle, AlertCircle, Camera, Mic } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'

/**
 * Recent Activity component showing latest system activities
 * Displays recognition history, training updates, and system events
 */
const RecentActivity = () => {
  // Sample activity data - in real app, this would come from an API
  const activities = [
    {
      id: 1,
      type: 'recognition',
      title: 'Gesture "Hello" recognized',
      description: 'Real-time recognition session',
      timestamp: '2 minutes ago',
      status: 'success',
      icon: Camera
    },
    {
      id: 2,
      type: 'synthesis',
      title: 'Text-to-speech generated',
      description: 'Converted "Good morning" to audio',
      timestamp: '5 minutes ago',
      status: 'success',
      icon: Mic
    },
    {
      id: 3,
      type: 'training',
      title: 'Model training completed',
      description: 'Accuracy improved to 94.2%',
      timestamp: '1 hour ago',
      status: 'success',
      icon: CheckCircle
    },
    {
      id: 4,
      type: 'recognition',
      title: 'Low confidence detection',
      description: 'Gesture not clearly recognized',
      timestamp: '2 hours ago',
      status: 'warning',
      icon: AlertCircle
    },
    {
      id: 5,
      type: 'system',
      title: 'New training data added',
      description: 'Added 150 new gesture samples',
      timestamp: '1 day ago',
      status: 'info',
      icon: CheckCircle
    }
  ]

  /**
   * Gets the appropriate status badge variant based on activity status
   * @param {string} status - The activity status
   * @returns {string} - Badge variant name
   */
  const getStatusVariant = (status) => {
    switch (status) {
      case 'success': return 'success'
      case 'warning': return 'warning'
      case 'error': return 'destructive'
      default: return 'secondary'
    }
  }

  /**
   * Gets the appropriate icon color based on activity status
   * @param {string} status - The activity status
   * @returns {string} - CSS color classes
   */
  const getIconColor = (status) => {
    switch (status) {
      case 'success': return 'text-green-600'
      case 'warning': return 'text-yellow-600'
      case 'error': return 'text-red-600'
      default: return 'text-blue-600'
    }
  }

  return (
    <Card>
      <CardHeader className="pb-4">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg font-semibold text-gray-800">
            Recent Activity
          </CardTitle>
          <Badge variant="outline" className="text-xs">
            Live
          </Badge>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {activities.map((activity, index) => {
            const Icon = activity.icon
            return (
              <motion.div
                key={activity.id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.1, duration: 0.3 }}
                className="flex items-start space-x-3 p-3 rounded-lg hover:bg-gray-50 transition-colors"
              >
                {/* Activity Icon */}
                <div className={`p-2 rounded-full bg-gray-100 ${getIconColor(activity.status)}`}>
                  <Icon className="w-4 h-4" />
                </div>

                {/* Activity Details */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <p className="text-sm font-medium text-gray-900">
                        {activity.title}
                      </p>
                      <p className="text-sm text-gray-500 mt-1">
                        {activity.description}
                      </p>
                    </div>
                    <Badge 
                      variant={getStatusVariant(activity.status)}
                      className="ml-2 text-xs"
                    >
                      {activity.status}
                    </Badge>
                  </div>
                  
                  {/* Timestamp */}
                  <div className="flex items-center mt-2 text-xs text-gray-400">
                    <Clock className="w-3 h-3 mr-1" />
                    {activity.timestamp}
                  </div>
                </div>
              </motion.div>
            )
          })}
        </div>

        {/* View All Link */}
        <div className="mt-4 pt-4 border-t border-gray-100">
          <button className="text-sm text-blue-600 hover:text-blue-800 font-medium">
            View all activity →
          </button>
        </div>
      </CardContent>
    </Card>
  )
}

export default RecentActivity
