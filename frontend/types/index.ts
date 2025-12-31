export interface AIProvider {
  id: string;
  name: string;
  description?: string;
  models: AIModel[];
}

export interface AIModel {
  id: string;           // Model ID used for API calls (e.g., 'gpt-5.2')
  dbId?: string;        // Database ID for CRUD operations
  name: string;
  description: string;
  contextWindow: number;
  costPer1kInput: number;
  costPer1kOutput: number;
  features: string[];
  recommended?: boolean;
  isCustom?: boolean;   // Legacy: For user-added custom models
  isBuiltIn?: boolean;  // True if model came with system
  isActive?: boolean;   // True if model is available for use
}

export interface ScanConfig {
  target: string;
  phases?: string[];
  useAI: boolean;
  aiProvider?: 'openai' | 'anthropic' | 'gemini';
  aiModel?: string;
  aiApiKey?: string;
}

export interface Vulnerability {
  type: string;
  severity: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'INFO';
  description: string;
  source: string;
  recommendation?: string;
}

export interface ScanResult {
  scan_id: string;
  status: string;
  target: string;
  summary: {
    total: number;
    critical: number;
    high: number;
    medium: number;
    low: number;
    info: number;
  };
  vulnerabilities: Vulnerability[];
  ai_analysis?: any;
}
