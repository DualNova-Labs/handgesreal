import React from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useNavigate, useLocation } from "react-router-dom";
import {
  Home,
  Camera,
  BookOpen,
  BarChart3,
  Settings,
  Users,
  Brain,
  Mic,
  FileText,
  Play,
  PenTool,
} from "lucide-react";
import { cn } from "@/lib/utils";

/**
 * Navigation items for the sidebar
 * Each item has an icon, label, path, and optional badge
 */
const navigationItems = [
  { icon: Home, label: "Dashboard", path: "/dashboard", badge: null },
  { icon: Camera, label: "Live Recognition", path: "/live", badge: "Live" },
  { icon: PenTool, label: "Air Drawing", path: "/air-drawing", badge: "New" },
  { icon: Play, label: "Demo & Test", path: "/demo", badge: null },
  { icon: BookOpen, label: "Gesture Library", path: "/library", badge: null },
  { icon: Brain, label: "AI Training", path: "/training", badge: "Beta" },
  {
    icon: FileText,
    label: "Translation History",
    path: "/history",
    badge: null,
  },
  { icon: BarChart3, label: "Analytics", path: "/analytics", badge: null },
  { icon: Users, label: "Community", path: "/community", badge: null },
  { icon: Mic, label: "Voice Synthesis", path: "/voice", badge: null },
  { icon: Settings, label: "Settings", path: "/settings", badge: null },
];

/**
 * Sidebar navigation component
 * @param {Object} props - Component props
 * @param {boolean} props.isOpen - Whether sidebar is open (mobile)
 * @param {Function} props.onItemClick - Callback when nav item is clicked (for mobile close)
 */
const Sidebar = ({ isOpen, onItemClick }) => {
  const navigate = useNavigate();
  const location = useLocation();
  const activePath = location.pathname;
  return (
    <>
      {/* Desktop Sidebar - Always visible on large screens */}
      <div className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 lg:pt-16 lg:bg-white lg:border-r lg:border-gray-200">
        <div className="flex flex-col flex-1 min-h-0 pt-4">
          <nav className="flex-1 px-3 pb-4">
            <div className="space-y-1">
              {navigationItems.map((item) => (
                <SidebarItem
                  key={item.path}
                  item={item}
                  isActive={activePath === item.path}
                  onClick={() => {
                    navigate(item.path);
                    onItemClick && onItemClick("close"); // Close mobile sidebar
                  }}
                />
              ))}
            </div>

            {/* Features section */}
            <div className="mt-8 pt-4 border-t border-gray-200">
              <h3 className="px-3 text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">
                Quick Access
              </h3>
              <div className="space-y-1">
                <div className="px-3 py-2 text-sm text-gray-600 bg-blue-50 rounded-lg">
                  <div className="flex items-center justify-between">
                    <span>Model Accuracy</span>
                    <span className="font-semibold text-blue-600">94.2%</span>
                  </div>
                </div>
                <div className="px-3 py-2 text-sm text-gray-600 bg-green-50 rounded-lg">
                  <div className="flex items-center justify-between">
                    <span>Active Users</span>
                    <span className="font-semibold text-green-600">1,247</span>
                  </div>
                </div>
              </div>
            </div>
          </nav>
        </div>
      </div>

      {/* Mobile Sidebar - Overlay */}
      <AnimatePresence>
        {isOpen && (
          <>
            {/* Backdrop */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 bg-gray-600 bg-opacity-75 z-40 lg:hidden"
              onClick={() => onItemClick("close")}
            />

            {/* Sidebar Panel */}
            <motion.div
              initial={{ x: -300 }}
              animate={{ x: 0 }}
              exit={{ x: -300 }}
              transition={{ type: "spring", damping: 25, stiffness: 200 }}
              className="fixed inset-y-0 left-0 z-50 w-64 bg-white shadow-xl lg:hidden"
            >
              <div className="flex flex-col h-full pt-16">
                <nav className="flex-1 px-3 pt-4 pb-4 overflow-y-auto">
                  <div className="space-y-1">
                    {navigationItems.map((item) => (
                      <SidebarItem
                        key={item.path}
                        item={item}
                        isActive={activePath === item.path}
                        onClick={() => {
                          navigate(item.path);
                          onItemClick && onItemClick("close"); // Close mobile sidebar
                        }}
                      />
                    ))}
                  </div>
                </nav>
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </>
  );
};

/**
 * Individual sidebar navigation item component
 * @param {Object} props - Component props
 * @param {Object} props.item - Navigation item object
 * @param {boolean} props.isActive - Whether this item is currently active
 * @param {Function} props.onClick - Click handler
 */
const SidebarItem = ({ item, isActive, onClick }) => {
  const Icon = item.icon;

  return (
    <motion.button
      whileHover={{ x: 4 }}
      whileTap={{ scale: 0.95 }}
      onClick={onClick}
      className={cn(
        "group flex items-center w-full px-3 py-2 text-sm font-medium rounded-lg transition-all duration-200",
        isActive
          ? "bg-blue-50 text-blue-700 border-r-2 border-blue-500"
          : "text-gray-700 hover:bg-gray-50 hover:text-gray-900",
      )}
    >
      <Icon
        className={cn(
          "mr-3 flex-shrink-0 h-5 w-5 transition-colors",
          isActive
            ? "text-blue-500"
            : "text-gray-400 group-hover:text-gray-500",
        )}
      />
      <span className="flex-1 text-left">{item.label}</span>
      {item.badge && (
        <span
          className={cn(
            "ml-2 px-2 py-0.5 text-xs font-medium rounded-full",
            item.badge === "Live"
              ? "bg-red-100 text-red-800"
              : item.badge === "New"
                ? "bg-green-100 text-green-800"
                : "bg-blue-100 text-blue-800",
          )}
        >
          {item.badge}
        </span>
      )}
    </motion.button>
  );
};

export default Sidebar;
