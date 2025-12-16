import React, { useState } from 'react'
import { motion } from 'framer-motion'
import { Search, Filter, Download, Trash2, Clock, Eye, Volume2, Copy } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'

/**
 * Translation History Page Component
 * Displays user's gesture recognition and translation history
 */
const TranslationHistory = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedFilter, setSelectedFilter] = useState('All')
  const [selectedItems, setSelectedItems] = useState([])

  // Sample translation history data
  const translationHistory = [
    {
      id: 1,
      timestamp: '2024-10-15 09:15:23',
      originalGesture: 'Hello',
      translatedText: 'Hello',
      confidence: 97,
      duration: '2.3s',
      audioGenerated: true,
      sessionId: 'sess_001'
    },
    {
      id: 2,
      timestamp: '2024-10-15 09:12:45',
      originalGesture: 'Thank you',
      translatedText: 'Thank you very much',
      confidence: 95,
      duration: '3.1s',
      audioGenerated: true,
      sessionId: 'sess_001'
    },
    {
      id: 3,
      timestamp: '2024-10-15 08:45:12',
      originalGesture: 'Good morning',
      translatedText: 'Good morning, how are you?',
      confidence: 92,
      duration: '4.2s',
      audioGenerated: false,
      sessionId: 'sess_002'
    },
    {
      id: 4,
      timestamp: '2024-10-15 08:30:55',
      originalGesture: 'Please',
      translatedText: 'Please help me',
      confidence: 89,
      duration: '2.8s',
      audioGenerated: true,
      sessionId: 'sess_002'
    },
    {
      id: 5,
      timestamp: '2024-10-14 16:22:18',
      originalGesture: 'I love you',
      translatedText: 'I love you too',
      confidence: 94,
      duration: '3.5s',
      audioGenerated: true,
      sessionId: 'sess_003'
    },
    {
      id: 6,
      timestamp: '2024-10-14 15:18:33',
      originalGesture: 'Help',
      translatedText: 'I need help',
      confidence: 88,
      duration: '2.1s',
      audioGenerated: false,
      sessionId: 'sess_003'
    }
  ]

  const filters = ['All', 'Today', 'Yesterday', 'This Week', 'High Confidence', 'Low Confidence']

  // Filter translations based on search term and selected filter
  const filteredTranslations = translationHistory.filter(item => {
    const matchesSearch = 
      item.originalGesture.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.translatedText.toLowerCase().includes(searchTerm.toLowerCase())
    
    let matchesFilter = true
    const itemDate = new Date(item.timestamp)
    const today = new Date()
    const yesterday = new Date(today)
    yesterday.setDate(yesterday.getDate() - 1)

    switch (selectedFilter) {
      case 'Today':
        matchesFilter = itemDate.toDateString() === today.toDateString()
        break
      case 'Yesterday':
        matchesFilter = itemDate.toDateString() === yesterday.toDateString()
        break
      case 'This Week':
        const weekAgo = new Date(today)
        weekAgo.setDate(weekAgo.getDate() - 7)
        matchesFilter = itemDate >= weekAgo
        break
      case 'High Confidence':
        matchesFilter = item.confidence >= 90
        break
      case 'Low Confidence':
        matchesFilter = item.confidence < 90
        break
      default:
        matchesFilter = true
    }

    return matchesSearch && matchesFilter
  })

  const handleSelectItem = (id) => {
    setSelectedItems(prev => 
      prev.includes(id) 
        ? prev.filter(item => item !== id)
        : [...prev, id]
    )
  }

  const handleSelectAll = () => {
    setSelectedItems(
      selectedItems.length === filteredTranslations.length 
        ? [] 
        : filteredTranslations.map(item => item.id)
    )
  }

  const handleDeleteSelected = () => {
    // In real app, this would call an API
    console.log('Deleting items:', selectedItems)
    setSelectedItems([])
  }

  const handleExport = () => {
    // In real app, this would export data
    console.log('Exporting translation history')
  }

  const playAudio = (text) => {
    if ('speechSynthesis' in window) {
      const utterance = new SpeechSynthesisUtterance(text)
      speechSynthesis.speak(utterance)
    }
  }

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text)
  }

  const getConfidenceColor = (confidence) => {
    if (confidence >= 95) return 'text-green-600 bg-green-50'
    if (confidence >= 85) return 'text-blue-600 bg-blue-50'
    if (confidence >= 75) return 'text-yellow-600 bg-yellow-50'
    return 'text-red-600 bg-red-50'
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
          <h1 className="text-3xl font-bold text-gray-900">Translation History</h1>
          <p className="text-gray-600">View and manage your gesture recognition history</p>
        </div>
        <div className="flex space-x-2">
          <Button variant="outline" onClick={handleExport}>
            <Download className="w-4 h-4 mr-2" />
            Export
          </Button>
          {selectedItems.length > 0 && (
            <Button variant="destructive" onClick={handleDeleteSelected}>
              <Trash2 className="w-4 h-4 mr-2" />
              Delete ({selectedItems.length})
            </Button>
          )}
        </div>
      </motion.div>

      {/* Search and Filters */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex flex-col lg:flex-row gap-4">
            {/* Search */}
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
                <Input
                  type="text"
                  placeholder="Search translations..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>

            {/* Filters */}
            <div className="flex space-x-2 overflow-x-auto">
              {filters.map((filter) => (
                <Button
                  key={filter}
                  variant={selectedFilter === filter ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setSelectedFilter(filter)}
                  className="whitespace-nowrap"
                >
                  {filter}
                </Button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-4">
            <div className="text-2xl font-bold text-blue-600">{translationHistory.length}</div>
            <p className="text-sm text-gray-600">Total Translations</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <div className="text-2xl font-bold text-green-600">
              {Math.round(translationHistory.reduce((acc, item) => acc + item.confidence, 0) / translationHistory.length)}%
            </div>
            <p className="text-sm text-gray-600">Avg. Confidence</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <div className="text-2xl font-bold text-purple-600">
              {translationHistory.filter(item => item.audioGenerated).length}
            </div>
            <p className="text-sm text-gray-600">With Audio</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <div className="text-2xl font-bold text-orange-600">
              {new Set(translationHistory.map(item => item.sessionId)).size}
            </div>
            <p className="text-sm text-gray-600">Sessions</p>
          </CardContent>
        </Card>
      </div>

      {/* History Table */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Translation Records</CardTitle>
          <div className="flex items-center space-x-2">
            <input
              type="checkbox"
              checked={selectedItems.length === filteredTranslations.length && filteredTranslations.length > 0}
              onChange={handleSelectAll}
              className="w-4 h-4"
            />
            <span className="text-sm text-gray-600">
              {filteredTranslations.length} results
            </span>
          </div>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {filteredTranslations.map((item, index) => (
              <motion.div
                key={item.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                className={`p-4 rounded-lg border transition-all ${
                  selectedItems.includes(item.id) 
                    ? 'bg-blue-50 border-blue-200' 
                    : 'bg-gray-50 hover:bg-gray-100 border-gray-200'
                }`}
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-start space-x-3">
                    <input
                      type="checkbox"
                      checked={selectedItems.includes(item.id)}
                      onChange={() => handleSelectItem(item.id)}
                      className="w-4 h-4 mt-1"
                    />
                    <div className="flex-1 space-y-3">
                      {/* Header */}
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          <Clock className="w-4 h-4 text-gray-400" />
                          <span className="text-sm text-gray-600">{item.timestamp}</span>
                          <Badge variant="outline" className="text-xs">
                            {item.sessionId}
                          </Badge>
                        </div>
                        <div className={`px-2 py-1 rounded-full text-xs font-medium ${getConfidenceColor(item.confidence)}`}>
                          {item.confidence}% confidence
                        </div>
                      </div>

                      {/* Content */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <p className="text-sm text-gray-600 mb-1">Original Gesture</p>
                          <p className="font-medium text-gray-900">{item.originalGesture}</p>
                        </div>
                        <div>
                          <p className="text-sm text-gray-600 mb-1">Translated Text</p>
                          <p className="font-medium text-gray-900">{item.translatedText}</p>
                        </div>
                      </div>

                      {/* Actions */}
                      <div className="flex items-center justify-between pt-2 border-t border-gray-200">
                        <div className="flex items-center space-x-4 text-sm text-gray-600">
                          <span>Duration: {item.duration}</span>
                          {item.audioGenerated && (
                            <Badge variant="success" className="text-xs">Audio Generated</Badge>
                          )}
                        </div>
                        <div className="flex items-center space-x-2">
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => copyToClipboard(item.translatedText)}
                          >
                            <Copy className="w-4 h-4" />
                          </Button>
                          {item.audioGenerated && (
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => playAudio(item.translatedText)}
                            >
                              <Volume2 className="w-4 h-4" />
                            </Button>
                          )}
                          <Button size="sm" variant="ghost">
                            <Eye className="w-4 h-4" />
                          </Button>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>

          {filteredTranslations.length === 0 && (
            <div className="text-center py-8">
              <Clock className="w-12 h-12 text-gray-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">No translations found</h3>
              <p className="text-gray-600">
                {searchTerm || selectedFilter !== 'All' 
                  ? 'Try adjusting your search or filters'
                  : 'Start using gesture recognition to see your history here'
                }
              </p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

export default TranslationHistory
