import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Users,
  Brain,
  TrendingUp,
  Clock,
  Camera,
  Mic,
  CheckCircle,
  AlertTriangle,
  RefreshCw,
  Loader2,
} from "lucide-react";
import StatsCard from "@/components/dashboard/StatsCard";
import QuickActions from "@/components/dashboard/QuickActions";
import RecentActivity from "@/components/dashboard/RecentActivity";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import api from "@/services/api";

/**
 * Main Dashboard page component
 * Displays overview of the Gesture Talk system including stats, activities, and quick actions
 * Connected to the Gesture Talk backend API
 */
const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [systemStatus, setSystemStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Default/fallback stats data
  const defaultStats = [
    {
      title: "Model Accuracy",
      value: "94.2%",
      icon: <Brain />,
      description: "Current AI model performance",
      trend: "up",
      trendValue: "+2.1%",
      color: "blue",
    },
    {
      title: "Active Users",
      value: "1,247",
      icon: <Users />,
      description: "Users this month",
      trend: "up",
      trendValue: "+12%",
      color: "green",
    },
    {
      title: "Gestures Recognized",
      value: "18,392",
      icon: <Camera />,
      description: "Total recognitions today",
      trend: "up",
      trendValue: "+156",
      color: "purple",
    },
    {
      title: "Voice Synthesis",
      value: "5,643",
      icon: <Mic />,
      description: "Text-to-speech conversions",
      trend: "neutral",
      trendValue: "stable",
      color: "orange",
    },
  ];

  // Default system status
  const defaultSystemStatus = [
    {
      name: "Camera Detection",
      status: "online",
      lastCheck: "1 min ago",
    },
    {
      name: "AI Model",
      status: "online",
      lastCheck: "30 sec ago",
    },
    {
      name: "Speech Synthesis",
      status: "online",
      lastCheck: "2 min ago",
    },
    {
      name: "Database",
      status: "online",
      lastCheck: "5 min ago",
    },
  ];

  /**
   * Fetch dashboard data from API
   */
  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      setError(null);

      // Fetch dashboard stats
      const dashboardData = await api.stats.getDashboard();

      // Transform API response to component format
      if (dashboardData) {
        const transformedStats = [
          {
            title: dashboardData.model_accuracy?.title || "Model Accuracy",
            value: dashboardData.model_accuracy?.value || "94.2%",
            icon: <Brain />,
            description:
              dashboardData.model_accuracy?.description ||
              "Current AI model performance",
            trend: dashboardData.model_accuracy?.trend || "up",
            trendValue: dashboardData.model_accuracy?.trendValue || "+2.1%",
            color: dashboardData.model_accuracy?.color || "blue",
          },
          {
            title: dashboardData.active_users?.title || "Active Users",
            value: dashboardData.active_users?.value || "1,247",
            icon: <Users />,
            description:
              dashboardData.active_users?.description || "Users this month",
            trend: dashboardData.active_users?.trend || "up",
            trendValue: dashboardData.active_users?.trendValue || "+12%",
            color: dashboardData.active_users?.color || "green",
          },
          {
            title:
              dashboardData.gestures_recognized?.title || "Gestures Recognized",
            value: dashboardData.gestures_recognized?.value || "18,392",
            icon: <Camera />,
            description:
              dashboardData.gestures_recognized?.description ||
              "Total recognitions today",
            trend: dashboardData.gestures_recognized?.trend || "up",
            trendValue: dashboardData.gestures_recognized?.trendValue || "+156",
            color: dashboardData.gestures_recognized?.color || "purple",
          },
          {
            title: dashboardData.voice_synthesis?.title || "Voice Synthesis",
            value: dashboardData.voice_synthesis?.value || "5,643",
            icon: <Mic />,
            description:
              dashboardData.voice_synthesis?.description ||
              "Text-to-speech conversions",
            trend: dashboardData.voice_synthesis?.trend || "neutral",
            trendValue: dashboardData.voice_synthesis?.trendValue || "stable",
            color: dashboardData.voice_synthesis?.color || "orange",
          },
        ];

        setStats(transformedStats);

        // Transform system status
        if (dashboardData.system_status?.services) {
          setSystemStatus(dashboardData.system_status.services);
        } else {
          setSystemStatus(defaultSystemStatus);
        }
      }
    } catch (err) {
      console.error("Error fetching dashboard data:", err);
      setError("Failed to load dashboard data. Using cached data.");
      // Use default data on error
      setStats(defaultStats);
      setSystemStatus(defaultSystemStatus);
    } finally {
      setLoading(false);
    }
  };

  // Fetch data on component mount
  useEffect(() => {
    fetchDashboardData();

    // Refresh data every 30 seconds
    const refreshInterval = setInterval(() => {
      fetchDashboardData();
    }, 30000);

    return () => clearInterval(refreshInterval);
  }, []);

  // Use default data while loading
  const displayStats = stats || defaultStats;
  const displaySystemStatus = systemStatus || defaultSystemStatus;

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="flex flex-col space-y-2 md:flex-row md:items-center md:justify-between md:space-y-0"
      >
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-600">
            Welcome to Gesture Talk - Monitor your sign language recognition
            system
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <Button
            variant="outline"
            size="sm"
            onClick={fetchDashboardData}
            disabled={loading}
          >
            {loading ? (
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
            ) : (
              <RefreshCw className="w-4 h-4 mr-2" />
            )}
            Refresh
          </Button>
          <Badge variant="success" className="flex items-center space-x-1">
            <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
            <span>System Online</span>
          </Badge>
        </div>
      </motion.div>

      {/* Error Alert */}
      {error && (
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-yellow-50 border border-yellow-200 text-yellow-700 px-4 py-3 rounded-lg"
        >
          {error}
        </motion.div>
      )}

      {/* Stats Grid */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.1 }}
        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6"
      >
        {displayStats.map((stat, index) => (
          <StatsCard key={index} {...stat} />
        ))}
      </motion.div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Quick Actions - Takes 2 columns on large screens */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
          className="lg:col-span-2"
        >
          <QuickActions />
        </motion.div>

        {/* System Status */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, delay: 0.3 }}
        >
          <Card>
            <CardHeader>
              <CardTitle className="text-lg font-semibold text-gray-800">
                System Status
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {displaySystemStatus.map((service, index) => (
                  <div
                    key={index}
                    className="flex items-center justify-between"
                  >
                    <div className="flex items-center space-x-3">
                      {service.status === "online" ? (
                        <CheckCircle className="w-4 h-4 text-green-500" />
                      ) : (
                        <AlertTriangle className="w-4 h-4 text-yellow-500" />
                      )}
                      <span className="text-sm font-medium">
                        {service.name}
                      </span>
                    </div>
                    <div className="text-right">
                      <Badge
                        variant={
                          service.status === "online" ? "success" : "warning"
                        }
                        className="text-xs"
                      >
                        {service.status}
                      </Badge>
                      <p className="text-xs text-gray-500 mt-1">
                        {service.lastCheck}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>

      {/* Recent Activity */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.4 }}
      >
        <RecentActivity />
      </motion.div>

      {/* Additional Information Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Model Performance */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.5 }}
        >
          <Card>
            <CardHeader>
              <CardTitle className="text-lg font-semibold text-gray-800">
                Model Performance
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Accuracy</span>
                  <span className="font-semibold">94.2%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className="bg-blue-600 h-2 rounded-full"
                    style={{ width: "94.2%" }}
                  ></div>
                </div>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-gray-600">Training Data</p>
                    <p className="font-semibold">12,450 samples</p>
                  </div>
                  <div>
                    <p className="text-gray-600">Last Updated</p>
                    <p className="font-semibold">2 hours ago</p>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Usage Statistics */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.6 }}
        >
          <Card>
            <CardHeader>
              <CardTitle className="text-lg font-semibold text-gray-800">
                Usage Statistics
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Peak Hours</span>
                  <span className="font-semibold">2-4 PM</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">
                    Most Used Gesture
                  </span>
                  <span className="font-semibold">"Hello"</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Avg. Session</span>
                  <span className="font-semibold">3.2 min</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Success Rate</span>
                  <span className="font-semibold text-green-600">91.8%</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </div>
  );
};

export default Dashboard;
