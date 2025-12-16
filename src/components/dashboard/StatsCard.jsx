import React from 'react'
import { motion } from 'framer-motion'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { cn } from '@/lib/utils'

/**
 * Statistics card component for displaying key metrics
 * @param {Object} props - Component props
 * @param {string} props.title - Card title
 * @param {string|number} props.value - Main value to display
 * @param {React.ReactNode} props.icon - Icon component
 * @param {string} props.description - Additional description
 * @param {string} props.trend - Trend indicator (up, down, neutral)
 * @param {string} props.trendValue - Trend percentage or value
 * @param {string} props.color - Color theme for the card
 */
const StatsCard = ({ 
  title, 
  value, 
  icon, 
  description, 
  trend, 
  trendValue, 
  color = 'blue' 
}) => {
  // Color variants for different themes
  const colorVariants = {
    blue: {
      bg: 'bg-blue-50',
      icon: 'text-blue-600',
      border: 'border-blue-200'
    },
    green: {
      bg: 'bg-green-50',
      icon: 'text-green-600',
      border: 'border-green-200'
    },
    purple: {
      bg: 'bg-purple-50',
      icon: 'text-purple-600',
      border: 'border-purple-200'
    },
    orange: {
      bg: 'bg-orange-50',
      icon: 'text-orange-600',
      border: 'border-orange-200'
    }
  }

  const colors = colorVariants[color] || colorVariants.blue

  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      transition={{ type: 'spring', stiffness: 300, damping: 20 }}
    >
      <Card className={cn("hover:shadow-md transition-shadow", colors.border)}>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-sm font-medium text-gray-600">
              {title}
            </CardTitle>
            <div className={cn("p-2 rounded-lg", colors.bg)}>
              <div className={cn("w-5 h-5", colors.icon)}>
                {icon}
              </div>
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-0">
          <div className="space-y-2">
            <div className="text-2xl font-bold text-gray-900">
              {value}
            </div>
            
            {(trend || trendValue) && (
              <div className="flex items-center space-x-2 text-sm">
                {trend && (
                  <span className={cn(
                    "flex items-center",
                    trend === 'up' ? 'text-green-600' : 
                    trend === 'down' ? 'text-red-600' : 
                    'text-gray-600'
                  )}>
                    {trend === 'up' && '↗'}
                    {trend === 'down' && '↘'}
                    {trend === 'neutral' && '→'}
                    {trendValue}
                  </span>
                )}
              </div>
            )}
            
            {description && (
              <p className="text-sm text-gray-500">
                {description}
              </p>
            )}
          </div>
        </CardContent>
      </Card>
    </motion.div>
  )
}

export default StatsCard
