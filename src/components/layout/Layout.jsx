import React, { useState } from 'react'
import Header from './Header'
import Sidebar from './Sidebar'
import Footer from './Footer'

/**
 * Main layout component that wraps the entire application
 * Handles sidebar state and responsive layout management
 * @param {Object} props - Component props
 * @param {React.ReactNode} props.children - Child components to render in main content area
 */
const Layout = ({ children }) => {
  // State for mobile sidebar visibility
  const [sidebarOpen, setSidebarOpen] = useState(false)

  /**
   * Toggles sidebar visibility on mobile devices
   */
  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen)
  }

  /**
   * Handles mobile sidebar close
   * @param {string} action - Action to perform ('close' to close sidebar)
   */
  const handleSidebarAction = (action) => {
    if (action === 'close') {
      setSidebarOpen(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <Header 
        toggleSidebar={toggleSidebar} 
        sidebarOpen={sidebarOpen}
      />
      
      <div className="flex flex-1">
        {/* Sidebar */}
        <Sidebar 
          isOpen={sidebarOpen}
          onItemClick={handleSidebarAction}
        />
        
        {/* Main Content Area */}
        <main className="flex-1 lg:ml-64 min-h-0 flex flex-col">
          {/* Content wrapper with proper padding and scrolling */}
          <div className="flex-1 p-4 lg:p-6 overflow-y-auto">
            <div className="max-w-7xl mx-auto">
              {children}
            </div>
          </div>
          
          {/* Footer */}
          <Footer />
        </main>
      </div>
    </div>
  )
}

export default Layout
