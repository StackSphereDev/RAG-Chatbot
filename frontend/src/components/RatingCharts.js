import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { 
  ChartBarIcon,
  DocumentTextIcon,
  ExclamationTriangleIcon,
  ChevronDownIcon,
  ChevronRightIcon,
  StarIcon
} from '@heroicons/react/24/outline';
import API_BASE_URL from '../api/config';

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
  @keyframes fadeIn {
    from {
      opacity: 0;
      transform: translateY(10px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }
  
  .animate-fadeIn {
    animation: fadeIn 0.5s ease-out forwards;
  }
  
  @keyframes slideIn {
    from {
      opacity: 0;
      transform: translateX(-20px);
    }
    to {
      opacity: 1;
      transform: translateX(0);
    }
  }
  
  .animate-slideIn {
    animation: slideIn 0.6s ease-out forwards;
  }
  
  @keyframes pulse {
    0%, 100% {
      opacity: 1;
    }
    50% {
      opacity: 0.8;
    }
  }
  
  .animate-pulse {
    animation: pulse 2s infinite;
  }
  
  @keyframes fillCircle {
    from {
      stroke-dashoffset: 283;
    }
    to {
      stroke-dashoffset: var(--target-offset);
    }
  }
  
  .animate-fillCircle {
    animation: fillCircle 1.5s ease-out forwards;
  }
`;
document.head.appendChild(style);

const RatingCharts = () => {
  const [ratings, setRatings] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [analyzingDocumentId, setAnalyzingDocumentId] = useState(null);
  const [expandedRows, setExpandedRows] = useState(new Set());
  const [expandedCards, setExpandedCards] = useState({
    feedback: false,
    summary: false
  });
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage] = useState(10);

  useEffect(() => {
    fetchDocuments();
    fetchRatings();
  }, []);

  const fetchDocuments = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/documents/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      const data = await response.json();
      setDocuments(data.documents || []);
    } catch (error) {
      console.error('Failed to fetch documents:', error);
    }
  };

  const fetchRatings = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/rating/list`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      const data = await response.json();
      setRatings(data.ratings || []);
      
      // Select first document with rating by default
      // if (data.ratings && data.ratings.length > 0) {
      //   setSelectedDocument(data.ratings[0]);
      // }
    } catch (error) {
      console.error('Failed to fetch ratings:', error);
    } finally {
      setLoading(false);
    }
  };

  const analyzeDocument = useCallback(async (documentId, forceRefresh = false) => {
    console.log('Starting analysis for document:', documentId);
    setAnalyzingDocumentId(documentId);
    try {
      const response = await fetch(`${API_BASE_URL}/api/rating/analyze`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          document_id: documentId,
          force_refresh: forceRefresh
        })
      });

      console.log('Response status:', response.status);
      
      if (!response.ok) {
        const errorData = await response.json();
        console.error('Error response:', errorData);
        throw new Error(errorData.detail || 'Failed to analyze document');
      }

      const data = await response.json();
      console.log('Analysis response:', data);
      
      // Update ratings list
      await fetchRatings();
      
      // Select the newly analyzed document
      const newRating = {
        document_id: data.document_id,
        document_title: documents.find(d => d.id === data.document_id)?.original_filename || 'Unknown',
        rating: data.rating,
        document_summary: data.document_summary,
        recommendations: data.recommendations
      };
      console.log('New rating:', newRating);
      
    } catch (error) {
      console.error('Failed to analyze document:', error);
      alert(`Analysis failed: ${error.message}`);
    } finally {
      setAnalyzingDocumentId(null);
    }
  }, [documents]);

  const getRatingColor = (score) => {
    if (score >= 8) return 'text-green-600';
    if (score >= 6) return 'text-yellow-600';
    return 'text-red-600';
  };

  const getRatingBgColor = (score) => {
    if (score >= 8) return 'bg-green-100';
    if (score >= 6) return 'bg-yellow-100';
    return 'bg-red-100';
  };

  // const getCircularProgressStyle = (score) => {
  //   const percentage = (score / 10) * 100;
  //   const circumference = 2 * Math.PI * 15; // radius = 15
  //   const strokeDashoffset = circumference - (percentage / 100) * circumference;
  //   return {
  //     strokeDasharray: `${circumference} ${circumference}`,
  //     strokeDashoffset: strokeDashoffset,
  //     transform: 'rotate(-90deg)',
  //     transformOrigin: 'center'
  //   };
  // };

  // const getRatingWidth = (score) => `${(score / 10) * 100}%`;

  // Memoize expensive computations
  const completedDocuments = useMemo(() => 
    documents.filter(doc => doc.processing_status === 'completed'), 
    [documents]
  );
  
  const totalPages = useMemo(() => 
    Math.ceil(completedDocuments.length / itemsPerPage), 
    [completedDocuments.length, itemsPerPage]
  );
  
  const currentDocuments = useMemo(() => {
    const startIndex = (currentPage - 1) * itemsPerPage;
    const endIndex = startIndex + itemsPerPage;
    return completedDocuments.slice(startIndex, endIndex);
  }, [completedDocuments, currentPage, itemsPerPage]);

  const handlePageChange = useCallback((page) => {
    setCurrentPage(page);
    // Clear expanded rows when changing pages
    setExpandedRows(new Set());
  }, []);

  const toggleRowExpansion = useCallback((documentId) => {
    const newExpanded = new Set(expandedRows);
    if (newExpanded.has(documentId)) {
      newExpanded.delete(documentId);
    } else {
      newExpanded.add(documentId);
    }
    setExpandedRows(newExpanded);
  }, [expandedRows]);

  const toggleCardExpansion = useCallback((cardType) => {
    setExpandedCards(prev => ({
      ...prev,
      [cardType]: !prev[cardType]
    }));
  }, []);

  // const renderRatingBar = (label, score, feedback) => (
  //   <div className="mb-3">
  //     <div className="flex justify-between items-center mb-1">
  //       <span className="text-xs font-medium text-gray-700">{label}</span>
  //       <span className={`text-xs font-bold px-1.5 py-0.5 rounded ${getRatingBgColor(score)} ${getRatingColor(score)}`}>
  //         {score}/10
  //       </span>
  //     </div>
  //     <div className="w-full bg-gray-200 rounded-full h-1.5">
  //       <div 
  //         className="bg-blue-600 h-1.5 rounded-full transition-all duration-300"
  //         style={{ width: getRatingWidth(score) }}
  //       />
  //     </div>
  //     {feedback && (
  //       <p className="text-xs text-gray-600 mt-1">{feedback}</p>
  //     )}
  //   </div>
  // );

  const CircularProgress = ({ score, size = 24 }) => {
    const [isAnimated, setIsAnimated] = useState(false);
    
    // Trigger animation when component mounts or score changes
    React.useEffect(() => {
      if (score !== null && score !== undefined) {
        setIsAnimated(false);
        setTimeout(() => setIsAnimated(true), 100);
      }
    }, [score]);

    if (score === null || score === undefined) {
      return (
        <div className="relative" style={{ width: size, height: size }}>
          <svg className="transform -rotate-90" width={size} height={size}>
            <circle
              cx={size/2}
              cy={size/2}
              r={size/2 - 2}
              stroke="#e5e7eb"
              strokeWidth="3"
              fill="none"
            />
          </svg>
          <div className="absolute inset-0 flex items-center justify-center">
            <span className="text-xs text-gray-400">—</span>
          </div>
        </div>
      );
    }

    const circumference = 2 * Math.PI * (size/2 - 2);
    const targetOffset = circumference - (score / 10) * circumference;

    return (
      <div className="relative group" style={{ width: size, height: size }}>
        <svg className="transform -rotate-90 transition-all duration-500 ease-out group-hover:scale-110" width={size} height={size}>
          {/* Background circle */}
          <circle
            cx={size/2}
            cy={size/2}
            r={size/2 - 2}
            stroke="#e5e7eb"
            strokeWidth="3"
            fill="none"
          />
          {/* Progress circle with animation */}
          <circle
            cx={size/2}
            cy={size/2}
            r={size/2 - 2}
            stroke={score >= 8 ? '#10b981' : score >= 6 ? '#f59e0b' : '#ef4444'}
            strokeWidth="3"
            fill="none"
            style={{
              strokeDasharray: circumference,
              strokeDashoffset: isAnimated ? targetOffset : circumference,
              transition: isAnimated ? 'stroke-dashoffset 1.5s ease-out' : 'none',
              '--target-offset': `${targetOffset}px`
            }}
            className="transition-all duration-500 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className={`text-xs font-bold ${getRatingColor(score)} transition-colors duration-300 animate-fadeIn`}>{score}</span>
        </div>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-4 p-4">
      {/* All Documents Table with Pagination */}
      <div className="bg-white rounded-lg shadow-sm p-4">
        <div className="flex justify-between items-center mb-3">
          <h3 className="text-lg font-semibold text-gray-900 flex items-center">
            <ChartBarIcon className="h-5 w-5 mr-2" />
            Document Analysis
          </h3>
          <div className="text-sm text-gray-500">
            Showing {(currentPage - 1) * itemsPerPage + 1}-{Math.min(currentPage * itemsPerPage, completedDocuments.length)} of {completedDocuments.length} documents
          </div>
        </div>
        
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Document
                </th>
                <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Status
                </th>
                <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Overall Rating
                </th>
                <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Date
                </th>
                <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {currentDocuments.map(doc => {
                const rating = ratings.find(r => r.document_id === doc.id);
                const isExpanded = expandedRows.has(doc.id);
                const isAnalyzing = analyzingDocumentId === doc.id;
                
                return (
                  <React.Fragment key={doc.id}>
                    <tr className="hover:bg-gray-50">
                      <td className="px-4 py-2 whitespace-nowrap">
                        <div className="flex items-center">
                          <button
                            onClick={() => toggleRowExpansion(doc.id)}
                            className="mr-2 text-gray-500 hover:text-gray-700"
                          >
                            {isExpanded ? (
                              <ChevronDownIcon className="h-4 w-4" />
                            ) : (
                              <ChevronRightIcon className="h-4 w-4" />
                            )}
                          </button>
                          <div>
                            <div className="text-sm font-medium text-gray-900 truncate max-w-xs">
                              {doc.original_filename}
                            </div>
                            <div className="text-xs text-gray-500">
                              {new Date(doc.created_at).toLocaleDateString()}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td className="px-4 py-2 whitespace-nowrap">
                        {rating ? (
                          <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-800">
                            Analyzed
                          </span>
                        ) : (
                          <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-yellow-100 text-yellow-800">
                            Not Analyzed
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-2 whitespace-nowrap">
                        {rating ? (
                          <div className="flex items-center">
                            <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getRatingBgColor(rating.rating.overall_score)} ${getRatingColor(rating.rating.overall_score)}`}>
                              {rating.rating.overall_score}/10
                            </span>
                          </div>
                        ) : (
                          <span className="text-gray-400 text-sm">—</span>
                        )}
                      </td>
                      <td className="px-4 py-2 whitespace-nowrap">
                        <div className="text-xs text-gray-500">
                          {new Date(doc.created_at).toLocaleDateString()}
                        </div>
                      </td>
                      <td className="px-4 py-2 whitespace-nowrap text-sm font-medium">
                        <button
                          onClick={() => analyzeDocument(doc.id, !!rating)}
                          disabled={isAnalyzing}
                          className="text-blue-600 hover:text-blue-900 disabled:opacity-50 flex items-center text-xs"
                        >
                          {isAnalyzing ? (
                            <>
                              <div className="animate-spin rounded-full h-3 w-3 border-b-2 border-blue-600 mr-1"></div>
                              Analyzing...
                            </>
                          ) : rating ? (
                            'Re-analyze'
                          ) : (
                            'Analyze'
                          )}
                        </button>
                      </td>
                    </tr>
                    
                    {/* Expanded Row - Details (for all documents) */}
                    {isExpanded && (
                      <tr>
                        <td colSpan="5" className="px-2 py-1 bg-blue-50">
                          <div className="relative">
                            <div className="pl-4">
                              {rating ? (
                                <div className="w-full">
                                  {/* Quick Stats Cards - Compact */}
                                  <div className="grid grid-cols-2 lg:grid-cols-4 gap-2 mb-4">
                                    <div className="bg-white rounded-lg p-3 text-center border border-gray-200 shadow-sm hover:shadow-md transition-all duration-300 transform hover:scale-105">
                                      <div className="flex justify-center mb-2">
                                        <CircularProgress score={rating.rating.skills} size={36} />
                                      </div>
                                      <div className="text-sm font-semibold text-gray-800">Skills</div>
                                      <div className={`text-base font-bold ${getRatingColor(rating.rating.skills)}`}>
                                        {rating.rating.skills}/10
                                      </div>
                                    </div>
                                    <div className="bg-white rounded-lg p-3 text-center border border-gray-200 shadow-sm hover:shadow-md transition-all duration-300 transform hover:scale-105">
                                      <div className="flex justify-center mb-2">
                                        <CircularProgress score={rating.rating.projects} size={36} />
                                      </div>
                                      <div className="text-sm font-semibold text-gray-800">Projects</div>
                                      <div className={`text-base font-bold ${getRatingColor(rating.rating.projects)}`}>
                                        {rating.rating.projects}/10
                                      </div>
                                    </div>
                                    <div className="bg-white rounded-lg p-3 text-center border border-gray-200 shadow-sm hover:shadow-md transition-all duration-300 transform hover:scale-105">
                                      <div className="flex justify-center mb-2">
                                        <CircularProgress score={rating.rating.experience} size={36} />
                                      </div>
                                      <div className="text-sm font-semibold text-gray-800">Experience</div>
                                      <div className={`text-base font-bold ${getRatingColor(rating.rating.experience)}`}>
                                        {rating.rating.experience}/10
                                      </div>
                                    </div>
                                    <div className="bg-white rounded-lg p-3 text-center border border-gray-200 shadow-sm hover:shadow-md transition-all duration-300 transform hover:scale-105">
                                      <div className="flex justify-center mb-2">
                                        <CircularProgress score={rating.rating.education} size={36} />
                                      </div>
                                      <div className="text-sm font-semibold text-gray-800">Education</div>
                                      <div className={`text-base font-bold ${getRatingColor(rating.rating.education)}`}>
                                        {rating.rating.education}/10
                                      </div>
                                    </div>
                                  </div>

                                  {/* Detailed Analysis */}
                                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
                                    {/* Left Column - Feedback */}
                                    <div className="bg-white rounded-lg border border-gray-200 shadow-sm hover:shadow-md transition-all duration-300">
                                      <button
                                        onClick={() => toggleCardExpansion('feedback')}
                                        className="w-full px-3 py-2 text-left flex items-center justify-between hover:bg-gray-50 transition-colors duration-200 rounded-t-lg"
                                      >
                                        <h4 className="text-sm font-semibold text-gray-900 flex items-center">
                                          <StarIcon className="h-4 w-4 mr-2 text-blue-600" />
                                          Detailed Feedback
                                        </h4>
                                        <ChevronDownIcon 
                                          className={`h-4 w-4 text-gray-500 transition-transform duration-200 ${expandedCards.feedback ? 'rotate-180' : ''}`}
                                        />
                                      </button>
                                      
                                      {expandedCards.feedback && (
                                        <div className="px-3 pb-3 animate-fadeIn">
                                          {(() => {
                                            let feedback = {};
                                            try {
                                              feedback = JSON.parse(rating.rating.feedback || '{}');
                                            } catch (e) {
                                              console.error('Failed to parse feedback:', e);
                                            }
                                            
                                            return (
                                              <div className="space-y-2">
                                                {Object.entries(feedback).map(([category, text], index) => (
                                                  <div key={`${category}-${index}`} className="border-l-2 border-blue-500 pl-2 py-1 rounded-r bg-gray-50 hover:bg-gray-100 transition-colors duration-200 animate-fadeIn" style={{animationDelay: `${index * 100}ms`}}>
                                                    <div className="text-sm font-semibold text-gray-800 capitalize mb-1">
                                                      {category}
                                                    </div>
                                                    <div className="text-xs text-gray-600 leading-relaxed">
                                                      {text || 'No feedback available'}
                                                    </div>
                                                  </div>
                                                ))}
                                              </div>
                                            );
                                          })()}
                                        </div>
                                      )}
                                    </div>

                                    {/* Right Column - Summary & Recommendations */}
                                    <div className="bg-white rounded-lg border border-gray-200 shadow-sm hover:shadow-md transition-all duration-300">
                                      <button
                                        onClick={() => toggleCardExpansion('summary')}
                                        className="w-full px-3 py-2 text-left flex items-center justify-between hover:bg-gray-50 transition-colors duration-200 rounded-t-lg"
                                      >
                                        <h4 className="text-sm font-semibold text-gray-900 flex items-center">
                                          <DocumentTextIcon className="h-4 w-4 mr-2 text-blue-600" />
                                          Summary & Insights
                                        </h4>
                                        <ChevronDownIcon 
                                          className={`h-4 w-4 text-gray-500 transition-transform duration-200 ${expandedCards.summary ? 'rotate-180' : ''}`}
                                        />
                                      </button>
                                      
                                      {expandedCards.summary && (
                                        <div className="px-3 pb-3 animate-fadeIn">
                                          <div className="mb-3">
                                            <h5 className="text-xs font-semibold text-gray-700 mb-1">Document Summary</h5>
                                            <div className="bg-gray-50 rounded-lg p-2 border border-gray-200">
                                              <p className="text-xs text-gray-600 leading-relaxed">
                                                {rating.document_summary || 'No summary available'}
                                              </p>
                                            </div>
                                          </div>

                                          {rating.recommendations && rating.recommendations.length > 0 && (
                                            <div>
                                              <h5 className="text-xs font-semibold text-gray-700 mb-1 flex items-center">
                                                <ExclamationTriangleIcon className="h-3 w-3 mr-1 text-yellow-500" />
                                                Recommendations
                                              </h5>
                                              <div className="space-y-1">
                                                {rating.recommendations.slice(0, 3).map((rec, index) => {
                                                  // Enhanced recommendations with better categorization
                                                  const getRecommendationIcon = (recommendation) => {
                                                    if (recommendation.toLowerCase().includes('skill') || recommendation.toLowerCase().includes('learn')) {
                                                      return '🎯';
                                                    } else if (recommendation.toLowerCase().includes('project') || recommendation.toLowerCase().includes('experience')) {
                                                      return '📋';
                                                    } else if (recommendation.toLowerCase().includes('education') || recommendation.toLowerCase().includes('certification')) {
                                                      return '🎓';
                                                    } else if (recommendation.toLowerCase().includes('format') || recommendation.toLowerCase().includes('structure')) {
                                                      return '📝';
                                                    }
                                                    return '💡';
                                                  };
                                                  
                                                  const getRecommendationColor = (recommendation) => {
                                                    if (recommendation.toLowerCase().includes('urgent') || recommendation.toLowerCase().includes('important')) {
                                                      return 'border-red-200 bg-red-50 hover:bg-red-100';
                                                    } else if (recommendation.toLowerCase().includes('consider') || recommendation.toLowerCase().includes('suggest')) {
                                                      return 'border-yellow-200 bg-yellow-50 hover:bg-yellow-100';
                                                    }
                                                    return 'border-blue-200 bg-blue-50 hover:bg-blue-100';
                                                  };
                                                  
                                                  return (
                                                    <div 
                                                      key={`rec-${doc.id}-${index}`} 
                                                      className={`flex items-start rounded-lg p-2 border transition-colors duration-200 animate-fadeIn ${getRecommendationColor(rec)}`} 
                                                      style={{animationDelay: `${(index + 4) * 100}ms`}}
                                                    >
                                                      <span className="mr-2 text-sm">{getRecommendationIcon(rec)}</span>
                                                      <span className="text-xs text-gray-700 flex-1">{rec}</span>
                                                    </div>
                                                  );
                                                })}
                                                {rating.recommendations.length > 3 && (
                                                  <div key="more-recs" className="text-xs text-gray-500 italic mt-1 px-2 py-1 bg-gray-100 rounded">
                                                    +{rating.recommendations.length - 3} more recommendations
                                                  </div>
                                                )}
                                              </div>
                                            </div>
                                          )}
                                        </div>
                                      )}
                                    </div>
                                  </div>
                                </div>
                              ) : (
                                <div className="text-center py-4 max-w-sm mx-auto">
                                  <div className="bg-white rounded-lg p-4 border border-gray-200 shadow-sm hover:shadow-md transition-all duration-300 animate-fadeIn">
                                    <ExclamationTriangleIcon className="h-8 w-8 text-yellow-500 mx-auto mb-2" />
                                    <h4 className="text-sm font-semibold text-gray-900 mb-1">No Analysis Available</h4>
                                    <p className="text-xs text-gray-600 mb-3">
                                      This document hasn't been analyzed yet. Click below to start the analysis and get detailed ratings.
                                    </p>
                                    <button
                                      onClick={() => analyzeDocument(doc.id, false)}
                                      disabled={analyzingDocumentId === doc.id}
                                      className="px-3 py-1.5 text-sm bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-all duration-300 transform hover:scale-105 shadow-sm"
                                    >
                                      {analyzingDocumentId === doc.id ? (
                                        <>
                                          <div className="animate-spin rounded-full h-3 w-3 border-b-2 border-white mr-2 inline"></div>
                                          Analyzing...
                                        </>
                                      ) : (
                                        'Analyze Document'
                                      )}
                                    </button>
                                  </div>
                                </div>
                              )}
                            </div>
                          </div>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
        
        {/* Pagination Controls */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between mt-3">
            <div className="text-xs text-gray-700">
              Page {currentPage} of {totalPages}
            </div>
            <div className="flex items-center space-x-1">
              <button
                onClick={() => handlePageChange(currentPage - 1)}
                disabled={currentPage === 1}
                className="px-2 py-1 text-xs border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Previous
              </button>
              
              {/* Page Numbers */}
              <div className="flex items-center space-x-1">
                {[...Array(totalPages)].map((_, index) => {
                  const pageNumber = index + 1;
                  const isCurrentPage = pageNumber === currentPage;
                  
                  // Show only current page, first, last, and pages around current
                  if (
                    pageNumber === 1 ||
                    pageNumber === totalPages ||
                    (pageNumber >= currentPage - 1 && pageNumber <= currentPage + 1)
                  ) {
                    return (
                      <button
                        key={`page-${pageNumber}`}
                        onClick={() => handlePageChange(pageNumber)}
                        className={`px-2 py-1 text-xs border rounded ${
                          isCurrentPage
                            ? 'bg-blue-600 text-white border-blue-600'
                            : 'border-gray-300 hover:bg-gray-50'
                        }`}
                      >
                        {pageNumber}
                      </button>
                    );
                  }
                  
                  // Show ellipsis for gaps
                  if (
                    (pageNumber === currentPage - 2 && currentPage > 3) ||
                    (pageNumber === currentPage + 2 && currentPage < totalPages - 2)
                  ) {
                    return <span key={`ellipsis-${pageNumber}`} className="px-1 text-gray-500 text-xs">...</span>;
                  }
                  
                  return null;
                })}
              </div>
              
              <button
                onClick={() => handlePageChange(currentPage + 1)}
                disabled={currentPage === totalPages}
                className="px-2 py-1 text-xs border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Next
              </button>
            </div>
          </div>
        )}
        
        {completedDocuments.length === 0 && (
          <div className="text-center py-6">
            <DocumentTextIcon className="h-10 w-10 text-gray-400 mx-auto mb-3" />
            <h3 className="text-sm font-medium text-gray-900 mb-2">No Documents Available</h3>
            <p className="text-xs text-gray-600">
              Upload and process some documents to see them here.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default RatingCharts;
