const API_BASE_URL = process.env.NODE_ENV === 'production' 
  ? ''  // In production, use relative URLs
  : 'http://localhost:8000';  // In development, use absolute URL

export default API_BASE_URL;
