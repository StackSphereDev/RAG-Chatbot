/* eslint-disable no-loop-func */
import React, { useState, useEffect, useRef } from 'react';
import Navbar from '../components/Navbar';
import API_BASE_URL from '../api/config';
import { 
  PaperAirplaneIcon,
  DocumentTextIcon,
  ChatBubbleLeftRightIcon
} from '@heroicons/react/24/outline';
import axios from 'axios';

const Chat = () => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [currentSession, setCurrentSession] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [selectedDocument, setSelectedDocument] = useState(null);
  const [isDocumentLocked, setIsDocumentLocked] = useState(false);
  const messagesEndRef = useRef(null);
  const [streamingMessage, setStreamingMessage] = useState('');

  useEffect(() => {
    fetchSessions();
    fetchDocuments();
    createNewSession();
  }, []);

  const fetchDocuments = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/documents/`);
      setDocuments(response.data.documents);
    } catch (error) {
      console.error('Failed to fetch documents:', error);
    }
  };

  const handleViewDocument = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/documents/${selectedDocument.id}/view`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      
      if (!response.ok) {
        throw new Error('Failed to fetch document');
      }
      
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = selectedDocument.original_filename;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      console.error('Error viewing document:', error);
    }
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingMessage]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const fetchSessions = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API_BASE_URL}/api/chat/sessions`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      console.log('Sessions data:', response.data.sessions);
      setSessions(response.data.sessions);
    } catch (error) {
      console.error('Failed to fetch sessions:', error);
    } finally {
      setLoading(false);
    }
  };

  const createNewSession = () => {
    const newSession = {
      id: null,
      title: 'New Chat',
      created_at: new Date().toISOString()
    };
    setCurrentSession(newSession);
    setMessages([]);
    setIsDocumentLocked(false); // Reset document lock for new session
  };

  const loadSession = async (sessionId) => {
    try {
      console.log('Loading session with ID:', sessionId);
      
      if (!sessionId) {
        console.error('Session ID is undefined');
        return;
      }
      
      const token = localStorage.getItem('token');
      console.log('Token available:', !!token);
      
      const response = await axios.get(`${API_BASE_URL}/api/chat/sessions/${sessionId}/history`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      console.log('Session history response:', response.data);
      setMessages(response.data.messages);
      
      // Find session by session_id only (since we're using UUID for API calls)
      const session = sessions.find(s => s.session_id === sessionId);
      console.log('Found session:', session);
      setCurrentSession(session);
      
      // Lock document if session has messages
      if (response.data.messages && response.data.messages.length > 0) {
        setIsDocumentLocked(true);
      }
    } catch (error) {
      console.error('Failed to load session:', error);
      console.error('Error response:', error.response?.data);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = {
      role: 'user',
      content: input,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);
    setIsDocumentLocked(true);

    try {
      // Use streaming endpoint for better UX
      const response = await fetch(`${API_BASE_URL}/api/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          message: input,
          session_id: currentSession?.session_id,
          document_id: selectedDocument?.id || null
        })
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let assistantMessage = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              
              if (data.chunk) {
                assistantMessage += data.chunk;
                setStreamingMessage(assistantMessage);
              } else if (data.done) {
                // Streaming complete
                setStreamingMessage('');
                setMessages(prev => [...prev, {
                  role: 'assistant',
                  content: assistantMessage,
                  timestamp: new Date().toISOString(),
                  metadata: { sources: data.sources }
                }]);
                // Sources are no longer displayed, so we don't need to set them
                
                // Update sessions list
                fetchSessions();
                
                // Update current session if it was new
                if (!currentSession?.session_id && data.session_id) {
                  setCurrentSession({
                    ...currentSession,
                    session_id: data.session_id
                  });
                }
              } else if (data.error) {
                throw new Error(data.error);
              }
            } catch (e) {
              console.error('Failed to parse chunk:', e);
            }
          }
        }
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date().toISOString()
      }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      
      <div className="flex h-[calc(100vh-4rem)]">
        {/* Sidebar */}
        <div className="w-64 bg-white border-r border-gray-200 flex flex-col">
          <div className="p-4 border-b border-gray-200">
            <button
              onClick={createNewSession}
              className="w-full flex items-center justify-center px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
            >
              <ChatBubbleLeftRightIcon className="h-5 w-5 mr-2" />
              New Chat
            </button>
          </div>
          
          <div className="flex-1 overflow-y-auto p-4">
            <h3 className="text-sm font-medium text-gray-900 mb-3">Chat History</h3>
            <div className="space-y-2">
              {sessions.map((session, index) => {
                // Always use session_id (UUID) for API calls, not id (ObjectId)
                const sessionIdForApi = session.session_id;
                console.log('Session object:', session);
                console.log('Session ID for API:', sessionIdForApi);
                console.log('Session ID types:', {
                  'session.session_id': session.session_id,
                  'session.id': session.id,
                  'sessionIdForApi': sessionIdForApi
                });
                return (
                <button
                  key={sessionIdForApi || session.id || index}
                  onClick={() => {
                    console.log('Clicked session:', sessionIdForApi);
                    console.log('Full session object being clicked:', session);
                    // Always use session_id for API calls
                    if (sessionIdForApi || session.id) {
                      loadSession(sessionIdForApi || session.id);
                    } else {
                      console.error('No session_id found in session:', session);
                      console.error('Available fields:', Object.keys(session));
                    }
                  }}
                  className={`w-full text-left px-3 py-2 rounded-md text-sm transition-colors ${
                    currentSession?.session_id === sessionIdForApi
                      ? 'bg-blue-100 text-blue-700'
                      : 'text-gray-600 hover:bg-gray-100'
                  }`}
                  style={{ cursor: 'pointer', pointerEvents: 'auto' }}
                >
                  <div className="truncate">{session.title}</div>
                  <div className="text-xs text-gray-400">
                    {new Date(session.updated_at).toLocaleDateString()}
                  </div>
                </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Main Chat Area */}
        <div className="flex-1 flex flex-col h-full">
          {/* Document Header */}
          {selectedDocument && (
            <div className="bg-blue-50 border-b border-blue-200 px-6 py-3 flex-shrink-0">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <DocumentTextIcon className="h-5 w-5 text-blue-600" />
                  <div>
                    <h4 className="text-sm font-medium text-blue-900">
                      Chatting with: {selectedDocument.original_filename}
                    </h4>
                    <p className="text-xs text-blue-600">
                      {isDocumentLocked ? "Document locked for this conversation" : "Select a different document before sending your first message"}
                    </p>
                  </div>
                </div>
                <button
                  onClick={handleViewDocument}
                  className="text-sm text-blue-600 hover:text-blue-800 underline flex items-center space-x-1"
                >
                  <DocumentTextIcon className="h-4 w-4" />
                  <span>View Document</span>
                </button>
              </div>
            </div>
          )}
          
          {/* Messages - Only this section scrolls */}
          <div className="flex-1 overflow-y-auto p-6 space-y-4">
            {messages.length === 0 && !loading && (
              <div className="text-center py-12">
                <ChatBubbleLeftRightIcon className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                <h3 className="text-lg font-medium text-gray-900 mb-2">
                  Start a conversation
                </h3>
                <p className="text-gray-600">
                  Ask questions about your uploaded documents.
                </p>
              </div>
            )}
            
            {messages.map((message, index) => (
              <div
                key={index}
                className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-3xl px-4 py-3 rounded-lg ${
                    message.role === 'user'
                      ? 'bg-blue-600 text-white'
                      : 'bg-white border border-gray-200 text-gray-900'
                  }`}
                >
                  <div className="whitespace-pre-wrap">{message.content}</div>
                  <div className={`text-xs mt-2 ${
                    message.role === 'user' ? 'text-blue-100' : 'text-gray-500'
                  }`}>
                    {new Date(message.timestamp).toLocaleTimeString()}
                  </div>
                </div>
              </div>
            ))}
            
            {streamingMessage && (
              <div className="flex justify-start">
                <div className="max-w-3xl px-4 py-3 rounded-lg bg-white border border-gray-200 text-gray-900">
                  <div className="whitespace-pre-wrap">{streamingMessage}</div>
                  <div className="flex space-x-1 mt-2">
                    <div className="w-2 h-2 bg-gray-400 rounded-full loading-dot"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full loading-dot"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full loading-dot"></div>
                  </div>
                </div>
              </div>
            )}
            
            {loading && !streamingMessage && (
              <div className="flex justify-start">
                <div className="px-4 py-3 rounded-lg bg-white border border-gray-200">
                  <div className="flex space-x-1">
                    <div className="w-2 h-2 bg-gray-400 rounded-full loading-dot"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full loading-dot"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full loading-dot"></div>
                  </div>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>

          {/* Input - Fixed at bottom */}
          <div className="border-t border-gray-200 bg-white p-4 flex-shrink-0">
            {/* Document Selector - Hide when locked */}
            {!isDocumentLocked && (
              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Select Document
                </label>
                <select
                  value={selectedDocument?.id || ''}
                  onChange={(e) => {
                    if (!isDocumentLocked) {
                      const doc = documents.find(d => d.id === e.target.value);
                      setSelectedDocument(doc || null);
                    }
                  }}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                >
                  <option value="">Choose a document...</option>
                  {documents.filter(doc => doc.processing_status === 'completed').map(doc => (
                    <option key={doc.id} value={doc.id}>
                      {doc.original_filename}
                    </option>
                  ))}
                </select>
                {selectedDocument && (
                  <div className="mt-2 flex items-center justify-between">
                    <span className="text-sm text-gray-600">
                      Selected: {selectedDocument.original_filename}
                    </span>
                    <button
                      onClick={handleViewDocument}
                      className="text-sm text-blue-600 hover:text-blue-800 underline"
                    >
                      View Document
                    </button>
                  </div>
                )}
              </div>
            )}
            
            <form onSubmit={handleSubmit} className="flex space-x-4">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={selectedDocument ? "Ask a question about this document..." : "Please select a document first..."}
                className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                disabled={loading || !selectedDocument}
              />
              <button
                type="submit"
                disabled={loading || !input.trim() || !selectedDocument}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                <PaperAirplaneIcon className="h-5 w-5" />
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Chat;
