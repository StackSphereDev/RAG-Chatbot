import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import Navbar from '../components/Navbar';
import RatingCharts from '../components/RatingCharts';
import API_BASE_URL from '../api/config';
import { 
  ChatBubbleLeftRightIcon,
  DocumentTextIcon,
  ChartBarIcon,
  PlusCircleIcon,
  StarIcon
} from '@heroicons/react/24/outline';
import axios from 'axios';

const Dashboard = () => {
  const { user } = useAuth();
  const [stats, setStats] = useState({
    chat_sessions: 0,
    total_messages: 0,
    uploaded_documents: 0,
    indexed_chunks: 0
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/chat/stats`);
      setStats(response.data);
    } catch (error) {
      console.error('Failed to fetch stats:', error);
    } finally {
      setLoading(false);
    }
  };

  const statCards = [
    {
      title: 'Chat Sessions',
      value: stats.chat_sessions,
      icon: ChatBubbleLeftRightIcon,
      color: 'bg-blue-500',
      link: '/chat'
    },
    {
      title: 'Total Messages',
      value: stats.total_messages,
      icon: ChatBubbleLeftRightIcon,
      color: 'bg-green-500',
      link: '/chat'
    },
    {
      title: 'Uploaded Documents',
      value: stats.uploaded_documents,
      icon: DocumentTextIcon,
      color: 'bg-purple-500',
      link: '/documents'
    },
    {
      title: 'Indexed Chunks',
      value: stats.indexed_chunks,
      icon: ChartBarIcon,
      color: 'bg-orange-500',
      link: '/documents'
    }
  ];

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="flex items-center justify-center h-96">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      
      <div className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        <div className="px-4 py-6 sm:px-0">
          {/* Welcome Section */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900">
              Welcome back, {user?.full_name}!
            </h1>
            <p className="mt-2 text-gray-600">
              Here's what's happening with your RAG chatbot today.
            </p>
          </div>

          {/* Quick Actions */}
          <div className="mb-8">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Quick Actions</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Link
                to="/chat"
                className="flex items-center justify-center px-4 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                <ChatBubbleLeftRightIcon className="h-5 w-5 mr-2" />
                Start New Chat
              </Link>
              <Link
                to="/documents"
                className="flex items-center justify-center px-4 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors"
              >
                <PlusCircleIcon className="h-5 w-5 mr-2" />
                Upload Document
              </Link>
            </div>
          </div>

          {/* Stats Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            {statCards.map((stat, index) => {
              const Icon = stat.icon;
              return (
                <Link
                  key={index}
                  to={stat.link}
                  className="bg-white overflow-hidden shadow rounded-lg hover:shadow-md transition-shadow"
                >
                  <div className="p-5">
                    <div className="flex items-center">
                      <div className={`flex-shrink-0 ${stat.color} rounded-md p-3`}>
                        <Icon className="h-6 w-6 text-white" />
                      </div>
                      <div className="ml-5 w-0 flex-1">
                        <dl>
                          <dt className="text-sm font-medium text-gray-500 truncate">
                            {stat.title}
                          </dt>
                          <dd className="text-lg font-semibold text-gray-900">
                            {stat.value.toLocaleString()}
                          </dd>
                        </dl>
                      </div>
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>

          {/* Document Rating Charts */}
          <div className="mb-8">
            <h2 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
              <StarIcon className="h-6 w-6 mr-2" />
              Document Rating Analysis
            </h2>
            <RatingCharts />
          </div>

          {/* Getting Started Guide */}
          <div className="bg-white shadow rounded-lg p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Getting Started</h2>
            <div className="space-y-4">
              <div className="flex items-start space-x-3">
                <div className="flex-shrink-0 w-6 h-6 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center text-sm font-semibold">
                  1
                </div>
                <div>
                  <h3 className="font-medium text-gray-900">Upload Documents</h3>
                  <p className="text-gray-600">Upload PDF or text files to build your knowledge base.</p>
                </div>
              </div>
              
              <div className="flex items-start space-x-3">
                <div className="flex-shrink-0 w-6 h-6 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center text-sm font-semibold">
                  2
                </div>
                <div>
                  <h3 className="font-medium text-gray-900">Process & Index</h3>
                  <p className="text-gray-600">Documents are automatically processed and indexed for fast retrieval.</p>
                </div>
              </div>
              
              <div className="flex items-start space-x-3">
                <div className="flex-shrink-0 w-6 h-6 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center text-sm font-semibold">
                  3
                </div>
                <div>
                  <h3 className="font-medium text-gray-900">Start Chatting</h3>
                  <p className="text-gray-600">Ask questions about your documents and get accurate answers.</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
