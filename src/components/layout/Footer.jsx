import React from 'react'
import { Heart, Github, Mail, ExternalLink } from 'lucide-react'

/**
 * Footer component with links, credits, and project information
 */
const Footer = () => {
  const currentYear = new Date().getFullYear()

  return (
    <footer className="bg-white border-t border-gray-200 mt-auto">
      <div className="max-w-7xl mx-auto px-4 py-6 lg:px-6">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
          {/* Left - Project info */}
          <div className="text-center md:text-left">
            <h3 className="font-semibold text-gray-800 mb-1">Gesture Talk</h3>
            <p className="text-sm text-gray-600">
              Bridging communication gaps through AI-powered sign language recognition
            </p>
          </div>

          {/* Center - Links */}
          <div className="flex justify-center space-x-6">
            <a 
              href="#" 
              className="flex items-center space-x-1 text-gray-600 hover:text-blue-600 transition-colors"
            >
              <Github size={16} />
              <span className="text-sm">GitHub</span>
              <ExternalLink size={12} />
            </a>
            <a 
              href="#" 
              className="flex items-center space-x-1 text-gray-600 hover:text-blue-600 transition-colors"
            >
              <Mail size={16} />
              <span className="text-sm">Contact</span>
            </a>
          </div>

          {/* Right - Copyright and attribution */}
          <div className="text-center md:text-right">
            <p className="text-sm text-gray-600 mb-1">
              © {currentYear} College Project
            </p>
            <p className="text-xs text-gray-500 flex items-center justify-center md:justify-end">
              Made with <Heart size={12} className="mx-1 text-red-500" /> for accessibility
            </p>
          </div>
        </div>

        {/* Technology stack (for educational purposes) */}
        <div className="mt-4 pt-4 border-t border-gray-100">
          <div className="text-center">
            <p className="text-xs text-gray-500 mb-2">Technology Stack</p>
            <div className="flex flex-wrap justify-center space-x-4 text-xs text-gray-400">
              <span>React.js</span>
              <span>•</span>
              <span>Tailwind CSS</span>
              <span>•</span>
              <span>Framer Motion</span>
              <span>•</span>
              <span>Python Flask</span>
              <span>•</span>
              <span>OpenCV</span>
              <span>•</span>
              <span>TensorFlow</span>
              <span>•</span>
              <span>MediaPipe</span>
            </div>
          </div>
        </div>
      </div>
    </footer>
  )
}

export default Footer
