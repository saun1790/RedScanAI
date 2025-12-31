-- Migration: Create ai_models table
-- Date: 2025-12-31
-- Description: Table to store AI models configuration (replaces localStorage)

CREATE TABLE IF NOT EXISTS AIModel (
    id VARCHAR(191) PRIMARY KEY,
    providerId VARCHAR(50) NOT NULL,  -- 'openai', 'anthropic', 'gemini'
    modelId VARCHAR(100) NOT NULL,    -- 'gpt-5.2', 'claude-sonnet-4-5-20250929', etc.
    name VARCHAR(100) NOT NULL,        -- Display name: 'GPT-5.2', 'Claude Sonnet 4.5'
    description TEXT,                  -- Model description
    contextWindow INT DEFAULT 128000,  -- Context window size in tokens
    costPer1kInput DECIMAL(10, 6) DEFAULT 0,   -- Cost per 1K input tokens
    costPer1kOutput DECIMAL(10, 6) DEFAULT 0,  -- Cost per 1K output tokens
    features TEXT,                     -- JSON array of features: ["Recommended", "Fast"]
    isActive BOOLEAN DEFAULT TRUE,     -- Whether model is visible/available
    isRecommended BOOLEAN DEFAULT FALSE, -- Whether model is recommended
    isBuiltIn BOOLEAN DEFAULT TRUE,    -- TRUE = came with system, FALSE = user added
    displayOrder INT DEFAULT 100,      -- Order to display in UI
    createdAt DATETIME DEFAULT CURRENT_TIMESTAMP,
    updatedAt DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    createdBy VARCHAR(191),            -- User ID who created it (NULL for built-in)
    
    -- Indexes
    INDEX idx_provider (providerId),
    INDEX idx_active (isActive),
    INDEX idx_display_order (displayOrder),
    UNIQUE KEY uk_provider_model (providerId, modelId)
);

-- Insert default OpenAI models
INSERT INTO AIModel (id, providerId, modelId, name, description, contextWindow, costPer1kInput, costPer1kOutput, features, isActive, isRecommended, isBuiltIn, displayOrder) VALUES
(UUID(), 'openai', 'gpt-5.2', 'GPT-5.2', 'Latest and most powerful GPT model', 128000, 0.00175, 0.014, '["Latest", "Most Powerful", "Best for complex tasks"]', TRUE, TRUE, TRUE, 1),
(UUID(), 'openai', 'gpt-5.1', 'GPT-5.1', 'Powerful GPT-5 series model', 128000, 0.00125, 0.01, '["Powerful", "Great for coding"]', TRUE, FALSE, TRUE, 2),
(UUID(), 'openai', 'gpt-5', 'GPT-5', 'Base GPT-5 model - excellent performance', 128000, 0.00125, 0.01, '["Powerful", "Great balance"]', TRUE, FALSE, TRUE, 3),
(UUID(), 'openai', 'gpt-5-mini', 'GPT-5 Mini', 'Smaller GPT-5 - fast and affordable', 128000, 0.00025, 0.002, '["Fast", "Cost-effective"]', TRUE, FALSE, TRUE, 4),
(UUID(), 'openai', 'o4-mini', 'o4-mini', 'Latest reasoning model - great for analysis', 128000, 0.0011, 0.0044, '["Reasoning", "Fast", "Cost-effective"]', TRUE, FALSE, TRUE, 5),
(UUID(), 'openai', 'o3', 'o3', 'Advanced reasoning model', 200000, 0.002, 0.008, '["Best reasoning", "Complex analysis"]', TRUE, FALSE, TRUE, 6),
(UUID(), 'openai', 'gpt-4.1', 'GPT-4.1', 'Improved GPT-4 - reliable and capable', 128000, 0.002, 0.008, '["Reliable", "Proven"]', TRUE, FALSE, TRUE, 7),
(UUID(), 'openai', 'gpt-4.1-mini', 'GPT-4.1 Mini', 'Fast and affordable GPT-4.1', 128000, 0.0004, 0.0016, '["Fast", "Cheapest", "Good for basic tasks"]', TRUE, FALSE, TRUE, 8),
(UUID(), 'openai', 'gpt-4o', 'GPT-4o', 'Legacy flagship model - fast, smart, multimodal', 128000, 0.0025, 0.01, '["Proven", "Vision capable"]', TRUE, FALSE, TRUE, 9),
(UUID(), 'openai', 'gpt-4o-mini', 'GPT-4o Mini', 'Legacy affordable model', 128000, 0.00015, 0.0006, '["Cheapest Legacy", "Fast"]', TRUE, FALSE, TRUE, 10);

-- Insert default Anthropic models
INSERT INTO AIModel (id, providerId, modelId, name, description, contextWindow, costPer1kInput, costPer1kOutput, features, isActive, isRecommended, isBuiltIn, displayOrder) VALUES
(UUID(), 'anthropic', 'claude-opus-4-5-20250929', 'Claude Opus 4.5', 'Premium model - maximum intelligence', 200000, 0.005, 0.025, '["Most Powerful", "Best reasoning", "Premium"]', TRUE, FALSE, TRUE, 1),
(UUID(), 'anthropic', 'claude-sonnet-4-5-20250929', 'Claude Sonnet 4.5', 'Best for complex agents and coding', 200000, 0.003, 0.015, '["Recommended", "Latest", "Best for coding"]', TRUE, TRUE, TRUE, 2),
(UUID(), 'anthropic', 'claude-haiku-4-5-20250929', 'Claude Haiku 4.5', 'Fastest model with near-frontier intelligence', 200000, 0.001, 0.005, '["Fastest", "Cost-effective", "Near-frontier"]', TRUE, FALSE, TRUE, 3),
(UUID(), 'anthropic', 'claude-sonnet-4-20250514', 'Claude Sonnet 4', 'Great balance of speed and quality', 200000, 0.003, 0.015, '["Fast", "Great for security"]', TRUE, FALSE, TRUE, 4),
(UUID(), 'anthropic', 'claude-3-5-sonnet-20241022', 'Claude 3.5 Sonnet', 'Previous gen, still excellent for security analysis', 200000, 0.003, 0.015, '["Proven", "Reliable", "Security focused"]', TRUE, FALSE, TRUE, 5);

-- Insert default Google Gemini models
INSERT INTO AIModel (id, providerId, modelId, name, description, contextWindow, costPer1kInput, costPer1kOutput, features, isActive, isRecommended, isBuiltIn, displayOrder) VALUES
(UUID(), 'gemini', 'gemini-3-pro-preview', 'Gemini 3 Pro Preview', 'Best model for multimodal and agentic tasks', 200000, 0.002, 0.012, '["Latest", "Most Powerful", "Agentic"]', TRUE, TRUE, TRUE, 1),
(UUID(), 'gemini', 'gemini-3-flash-preview', 'Gemini 3 Flash Preview', 'Intelligent model built for speed with search', 1000000, 0.0005, 0.003, '["Fast", "Search enabled", "1M context"]', TRUE, FALSE, TRUE, 2),
(UUID(), 'gemini', 'gemini-2.5-pro', 'Gemini 2.5 Pro', 'Excellent for coding and complex reasoning', 1000000, 0.00125, 0.01, '["Coding", "Reasoning", "1M context"]', TRUE, FALSE, TRUE, 3),
(UUID(), 'gemini', 'gemini-2.5-flash', 'Gemini 2.5 Flash', 'Hybrid reasoning with thinking budgets', 1000000, 0.0003, 0.0025, '["Fast", "Reasoning", "Great value"]', TRUE, FALSE, TRUE, 4),
(UUID(), 'gemini', 'gemini-2.5-flash-lite', 'Gemini 2.5 Flash-Lite', 'Most cost effective model for scale', 1000000, 0.0001, 0.0004, '["Cheapest", "High throughput", "1M context"]', TRUE, FALSE, TRUE, 5),
(UUID(), 'gemini', 'gemini-2.0-flash', 'Gemini 2.0 Flash', 'Balanced multimodal model with 1M context', 1000000, 0.0001, 0.0004, '["Multimodal", "Agents", "1M context"]', TRUE, FALSE, TRUE, 6);
