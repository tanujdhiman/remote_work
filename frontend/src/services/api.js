import axios from 'axios';

// Create axios instance with proper configuration
const api = axios.create({
  baseURL: '/api',
  withCredentials: true,  // CRUCIAL: This ensures session cookies are sent
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to ensure credentials are always sent
api.interceptors.request.use(
  (config) => {
    // Ensure credentials are always included
    config.withCredentials = true;
    
    // Add ngrok headers if needed
    if (window.location.hostname.includes('ngrok')) {
      config.headers['ngrok-skip-browser-warning'] = 'true';
      config.headers['Accept'] = 'application/json';
      config.headers['Cache-Control'] = 'no-cache';
    }
    
    console.log(`🚀 API Request: ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('🚨 Request Error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor for better error handling
api.interceptors.response.use(
  (response) => {
    console.log(`✅ API Response: ${response.config.method?.toUpperCase()} ${response.config.url} - ${response.status}`);
    return response;
  },
  (error) => {
    console.error(`❌ API Error: ${error.config?.method?.toUpperCase()} ${error.config?.url} - ${error.response?.status}`);
    
    // Handle authentication errors
    if (error.response?.status === 401) {
      console.log('🔒 Authentication required - redirecting to login');
      // Don't auto-redirect here as it might interfere with the auth context
    }
    
    // Handle 308 redirects (trailing slash issues)
    if (error.response?.status === 308) {
      console.warn('⚠️ 308 Redirect detected - check route trailing slashes');
    }
    
    return Promise.reject(error);
  }
);

export default api;
