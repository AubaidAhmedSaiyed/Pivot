import { API_BASE_URL, apiRequest, getAccessToken } from './apiClient';

export function analyzeSchema(body) {
  return apiRequest('/api/schema/analyze', { method: 'POST', body });
}

export function predictComplexity(body) {
  return apiRequest('/api/ml/predict-complexity', { method: 'POST', body });
}

export function generateMigrationSql(body) {
  return apiRequest('/api/migration/generate-sql', { method: 'POST', body });
}

export function reviewMigration(body) {
  return apiRequest('/api/migration/review', { method: 'POST', body });
}

export function diffSchema(body) {
  return apiRequest('/api/schema/diff', { method: 'POST', body });
}

export function createProjectMigration(projectId, sourceSql) {
  return apiRequest(`/api/projects/${projectId}/migrations`, {
    method: 'POST',
    body: { source_sql: sourceSql },
  });
}

export async function downloadMigrationReportPdf(projectId, migrationId) {
  const token = getAccessToken();
  const headers = new Headers();
  if (token) headers.set('Authorization', `Bearer ${token}`);

  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/migrations/${migrationId}/report`,
    { method: 'GET', headers }
  );

  if (!response.ok) {
    let detail = `Report download failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) detail = data.detail;
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail);
  }

  return response.blob();
}
