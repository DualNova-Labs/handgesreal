import React, { useState, useEffect } from "react";
import { motion } from "framer-motion";
import {
  Search,
  Filter,
  Eye,
  Play,
  BookOpen,
  RefreshCw,
  Loader2,
} from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Badge } from "@/components/ui/Badge";
import api from "@/services/api";

/**
 * Gesture Library page component
 * Displays a catalog of available sign language gestures with search and filter
 * Connected to the Gesture Talk backend API
 */
const GestureLibrary = () => {
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("All");
  const [gestures, setGestures] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Fetch gestures from API
  const fetchGestures = async () => {
    try {
      setLoading(true);
      setError(null);

      const data = await api.gestures.getLibrary(searchTerm, selectedCategory);
      setGestures(data);
    } catch (err) {
      console.error("Error fetching gestures:", err);
      setError("Failed to load gestures. Please try again.");
      // Fall back to demo data on error
      setGestures(demoGestures);
    } finally {
      setLoading(false);
    }
  };

  // Fetch categories from API
  const fetchCategories = async () => {
    try {
      const data = await api.gestures.getCategories();
      const categoryNames = ["All", ...data.map((cat) => cat.name)];
      setCategories(categoryNames);
    } catch (err) {
      console.error("Error fetching categories:", err);
      // Fall back to default categories
      setCategories([
        "All",
        "Greetings",
        "Polite",
        "Emergency",
        "Emotions",
        "Numbers",
        "Alphabet",
      ]);
    }
  };

  // Initial data fetch
  useEffect(() => {
    fetchCategories();
  }, []);

  // Fetch gestures when search or category changes
  useEffect(() => {
    const debounceTimer = setTimeout(() => {
      fetchGestures();
    }, 300);

    return () => clearTimeout(debounceTimer);
  }, [searchTerm, selectedCategory]);

  // Demo/fallback gesture data
  const demoGestures = [
    {
      id: 1,
      name: "Hello",
      category: "Greetings",
      description: "Basic greeting gesture",
      difficulty: "Easy",
      confidence: 97,
      usage: "High",
      videoUrl: "/demo/hello.mp4",
    },
    {
      id: 2,
      name: "Thank you",
      category: "Polite",
      description: "Expression of gratitude",
      difficulty: "Easy",
      confidence: 95,
      usage: "High",
      videoUrl: "/demo/thank-you.mp4",
    },
    {
      id: 3,
      name: "Good morning",
      category: "Greetings",
      description: "Morning greeting",
      difficulty: "Medium",
      confidence: 92,
      usage: "Medium",
      videoUrl: "/demo/good-morning.mp4",
    },
    {
      id: 4,
      name: "Please",
      category: "Polite",
      description: "Polite request gesture",
      difficulty: "Easy",
      confidence: 94,
      usage: "High",
      videoUrl: "/demo/please.mp4",
    },
    {
      id: 5,
      name: "Help",
      category: "Emergency",
      description: "Request for assistance",
      difficulty: "Medium",
      confidence: 89,
      usage: "Medium",
      videoUrl: "/demo/help.mp4",
    },
    {
      id: 6,
      name: "I love you",
      category: "Emotions",
      description: "Expression of affection",
      difficulty: "Hard",
      confidence: 91,
      usage: "Low",
      videoUrl: "/demo/i-love-you.mp4",
    },
  ];

  const getDifficultyColor = (difficulty) => {
    switch (difficulty) {
      case "Easy":
        return "success";
      case "Medium":
        return "warning";
      case "Hard":
        return "destructive";
      default:
        return "secondary";
    }
  };

  const getUsageColor = (usage) => {
    switch (usage) {
      case "High":
        return "success";
      case "Medium":
        return "warning";
      case "Low":
        return "secondary";
      default:
        return "secondary";
    }
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-col space-y-2"
      >
        <h1 className="text-3xl font-bold text-gray-900">Gesture Library</h1>
        <p className="text-gray-600">
          Browse and learn sign language gestures supported by Gesture Talk
        </p>
      </motion.div>

      {/* Error Alert */}
      {error && (
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-yellow-50 border border-yellow-200 text-yellow-700 px-4 py-3 rounded-lg flex items-center justify-between"
        >
          <span>{error}</span>
          <Button variant="ghost" size="sm" onClick={fetchGestures}>
            <RefreshCw className="w-4 h-4 mr-2" />
            Retry
          </Button>
        </motion.div>
      )}

      {/* Search and Filter */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex flex-col md:flex-row gap-4">
            {/* Search */}
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
                <Input
                  type="text"
                  placeholder="Search gestures..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>

            {/* Category Filter */}
            <div className="flex space-x-2 overflow-x-auto pb-2">
              {categories.map((category) => (
                <Button
                  key={category}
                  variant={
                    selectedCategory === category ? "default" : "outline"
                  }
                  size="sm"
                  onClick={() => setSelectedCategory(category)}
                  className="whitespace-nowrap"
                >
                  {category}
                </Button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Results Info */}
      <div className="flex items-center justify-between">
        <p className="text-sm text-gray-600">
          {loading ? "Loading..." : `Showing ${gestures.length} gestures`}
        </p>
        <Button
          variant="outline"
          size="sm"
          onClick={fetchGestures}
          disabled={loading}
        >
          {loading ? (
            <Loader2 className="w-4 h-4 mr-2 animate-spin" />
          ) : (
            <RefreshCw className="w-4 h-4 mr-2" />
          )}
          Refresh
        </Button>
      </div>

      {/* Loading State */}
      {loading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 text-blue-500 animate-spin" />
        </div>
      )}

      {/* Gesture Grid */}
      {!loading && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {gestures.map((gesture, index) => (
            <motion.div
              key={gesture.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1, duration: 0.3 }}
            >
              <Card className="hover:shadow-lg transition-shadow cursor-pointer">
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div>
                      <CardTitle className="text-lg">{gesture.name}</CardTitle>
                      <p className="text-sm text-gray-600 mt-1">
                        {gesture.description}
                      </p>
                    </div>
                    <Badge variant="outline" className="text-xs">
                      {gesture.category}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  {/* Video Preview Area */}
                  <div className="w-full h-32 bg-gray-100 rounded-lg mb-4 flex items-center justify-center">
                    <div className="text-center text-gray-500">
                      <BookOpen className="w-8 h-8 mx-auto mb-2" />
                      <p className="text-sm">Gesture Demo</p>
                    </div>
                  </div>

                  {/* Gesture Stats */}
                  <div className="grid grid-cols-2 gap-4 mb-4 text-sm">
                    <div>
                      <p className="text-gray-600">Difficulty</p>
                      <Badge
                        variant={getDifficultyColor(gesture.difficulty)}
                        className="text-xs"
                      >
                        {gesture.difficulty}
                      </Badge>
                    </div>
                    <div>
                      <p className="text-gray-600">Usage</p>
                      <Badge
                        variant={getUsageColor(gesture.usage)}
                        className="text-xs"
                      >
                        {gesture.usage}
                      </Badge>
                    </div>
                    <div className="col-span-2">
                      <p className="text-gray-600">Recognition Accuracy</p>
                      <div className="flex items-center space-x-2 mt-1">
                        <div className="flex-1 bg-gray-200 rounded-full h-2">
                          <div
                            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                            style={{ width: `${gesture.confidence}%` }}
                          />
                        </div>
                        <span className="text-sm font-medium">
                          {gesture.confidence}%
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex space-x-2">
                    <Button variant="default" size="sm" className="flex-1">
                      <Play className="w-4 h-4 mr-2" />
                      Demo
                    </Button>
                    <Button variant="outline" size="sm">
                      <Eye className="w-4 h-4" />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>
      )}

      {/* Empty State */}
      {!loading && gestures.length === 0 && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-center py-12"
        >
          <BookOpen className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-gray-900 mb-2">
            No gestures found
          </h3>
          <p className="text-gray-600 mb-4">
            Try adjusting your search terms or filters
          </p>
          <Button
            variant="outline"
            onClick={() => {
              setSearchTerm("");
              setSelectedCategory("All");
            }}
          >
            Clear Filters
          </Button>
        </motion.div>
      )}
    </div>
  );
};

export default GestureLibrary;
