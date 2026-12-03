/**
 * API client for MailClean Pro backend.
 * 
 * Base URL defaults to http://localhost:8000 in development.
 * Configure via VITE_API_URL environment variable.
 */
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000, // 30 seconds
  headers: {
    'Content-Type': 'application/json',
  },
});

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // Normalize error structure
    const errorResponse = {
      message: 'An unexpected error occurred',
      status: error.response?.status,
      data: error.response?.data,
    };

    if (error.response) {
      // Server responded with error status
      errorResponse.message = error.response.data?.detail || error.response.data?.message || error.message;
    } else if (error.request) {
      // Request made but no response
      errorResponse.message = 'No response from server. Please check your connection.';
    } else {
      // Request setup error
      errorResponse.message = error.message;
    }

    return Promise.reject(errorResponse);
  }
);

/**
 * Upload a CSV or XLSX file.
 * @param {File} file - The file to upload
 * @param {string} [emailColumn] - Optional: explicitly specify the email column name
 * @returns {Promise<{input_id: string, filename: string, total_rows: number, detected_columns: string[], suggested_email_column: string}>}
 */
export const uploadFile = async (file, emailColumn = null) => {
  const formData = new FormData();
  formData.append('file', file);
  if (emailColumn) {
    formData.append('email_column', emailColumn);
  }

  const response = await apiClient.post('/api/v1/input/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });

  return response.data;
};

/**
 * Paste email addresses as plain text.
 * @param {string} content - The pasted email content (newline/comma/semicolon separated)
 * @returns {Promise<{input_id: string, total_emails: number, preview_emails: string[]}>}
 */
export const pasteEmails = async (content) => {
  const response = await apiClient.post('/api/v1/input/paste', { content });
  return response.data;
};

/**
 * Get preview data for an uploaded/pasted input.
 * @param {string} inputId - The input ID returned from upload or paste
 * @returns {Promise<{metadata: object, preview_rows: array, has_headers: boolean}>}
 */
export const getPreview = async (inputId) => {
  const response = await apiClient.get(`/api/v1/input/${inputId}/preview`);
  return response.data;
};

/**
 * Delete an input and its associated temporary files.
 * @param {string} inputId - The input ID to delete
 * @returns {Promise<void>}
 */
export const deleteInput = async (inputId) => {
  await apiClient.delete(`/api/v1/input/${inputId}`);
};

/**
 * Start a verification job.
 * @param {string} inputId - The input ID from upload/paste
 * @param {object} config - Verification config: { email_column, check_dns, exclude_disposable, keep_unknown }
 * @returns {Promise<{job_id: string, status: string, total: number, processed: number, counts: object}>}
 */
export const startVerification = async (inputId, config) => {
  const response = await apiClient.post('/api/v1/verify/start', {
    input_id: inputId,
    config: {
      email_column: config.emailColumn || 'email',
      check_dns: config.checkDns !== false,
      exclude_disposable: config.excludeDisposable !== false,
      keep_unknown: config.keepUnknown !== false,
    },
  });
  return response.data;
};

/**
 * Poll job progress.
 * @param {string} jobId - The job ID returned from startVerification
 * @returns {Promise<{job_id: string, status: string, total: number, processed: number, counts: object}>}
 */
export const getJobProgress = async (jobId) => {
  const response = await apiClient.get(`/api/v1/verify/${jobId}/progress`);
  return response.data;
};

/**
 * Get full verification results for a completed job.
 * @param {string} jobId - The job ID
 * @returns {Promise<{job_id: string, total: number, counts: object, results: array}>}
 */
export const getJobResults = async (jobId) => {
  const response = await apiClient.get(`/api/v1/verify/${jobId}/results`);
  return response.data;
};

/**
 * Cancel a running verification job.
 * @param {string} jobId - The job ID to cancel
 * @returns {Promise<{message: string}>}
 */
export const cancelJob = async (jobId) => {
  const response = await apiClient.post(`/api/v1/verify/${jobId}/cancel`);
  return response.data;
};

/**
 * Health check endpoint.
 * @returns {Promise<{status: string, timestamp: string, service: string, version: string}>}
 */
export const healthCheck = async () => {
  const response = await apiClient.get('/health');
  return response.data;
};

export default apiClient;
