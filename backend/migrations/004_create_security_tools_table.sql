-- Migration: Create SecurityTool table
-- Date: 2026-01-03
-- Description: Store security tools metadata, versions, and installation status

CREATE TABLE IF NOT EXISTS SecurityTool (
    id VARCHAR(36) PRIMARY KEY DEFAULT (UUID()),
    name VARCHAR(100) NOT NULL UNIQUE,
    command VARCHAR(100) NOT NULL,
    description TEXT,
    category ENUM('Reconnaissance', 'Vulnerability Scanning', 'Injection Testing', 'Directory Enumeration', 'CMS Specific', 'Cryptography', 'WAF Detection') NOT NULL,
    website VARCHAR(255),
    githubRepo VARCHAR(100),
    purpose TEXT,
    installCommand TEXT,
    versionArgs VARCHAR(255) DEFAULT '--version',
    versionPattern VARCHAR(255),
    isRequired BOOLEAN DEFAULT FALSE,
    isInstalled BOOLEAN DEFAULT FALSE,
    installedVersion VARCHAR(50),
    latestVersion VARCHAR(50),
    installLocation ENUM('system', 'venv', 'manual') DEFAULT 'system',
    owaspCategories JSON,
    lastChecked DATETIME,
    displayOrder INT DEFAULT 100,
    isActive BOOLEAN DEFAULT TRUE,
    createdAt DATETIME DEFAULT CURRENT_TIMESTAMP,
    updatedAt DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Insert default tools
INSERT INTO SecurityTool (name, command, description, category, website, githubRepo, purpose, installCommand, versionArgs, versionPattern, isRequired, installLocation, owaspCategories, displayOrder) VALUES

-- Core System Tools (brew/apt)
('Nmap', 'nmap', 'Network exploration and security auditing tool', 'Reconnaissance', 'https://nmap.org', 'nmap/nmap', 'Port scanning (top 1000 ports), service detection, OS fingerprinting', 'brew install nmap', '--version', 'Nmap version ([\\d.]+)', TRUE, 'system', '["A05:2021 - Security Misconfiguration"]', 1),

('Nikto', 'nikto', 'Web server vulnerability scanner', 'Vulnerability Scanning', 'https://cirt.net/Nikto2', 'sullo/nikto', 'Detect dangerous files, outdated software, server misconfigurations', 'brew install nikto', '-Version', '([\\d.]+)', TRUE, 'system', '["A05:2021 - Security Misconfiguration", "A06:2021 - Vulnerable Components"]', 2),

('Nuclei', 'nuclei', 'Fast and customizable vulnerability scanner', 'Vulnerability Scanning', 'https://nuclei.projectdiscovery.io', 'projectdiscovery/nuclei', 'Template-based scanning for CVEs, misconfigurations, exposed panels', 'brew install nuclei', '-version', 'v?([\\d.]+)', TRUE, 'system', '["A03:2021 - Injection", "A05:2021 - Security Misconfiguration", "A06:2021 - Vulnerable Components"]', 3),

('SQLMap', 'sqlmap', 'Automatic SQL injection and database takeover tool', 'Injection Testing', 'https://sqlmap.org', 'sqlmapproject/sqlmap', 'Detect and exploit SQL injection vulnerabilities', 'brew install sqlmap', '--version', '([\\d.]+(?:#stable|#dev)?)', TRUE, 'system', '["A03:2021 - Injection"]', 4),

('Gobuster', 'gobuster', 'Directory and file brute-forcing tool', 'Directory Enumeration', 'https://github.com/OJ/gobuster', 'OJ/gobuster', 'Discover hidden directories, files, and virtual hosts', 'brew install gobuster', 'version', 'v?([\\d.]+)', TRUE, 'system', '["A01:2021 - Broken Access Control", "A05:2021 - Security Misconfiguration"]', 5),

('Subfinder', 'subfinder', 'Subdomain discovery tool', 'Reconnaissance', 'https://github.com/projectdiscovery/subfinder', 'projectdiscovery/subfinder', 'Passive subdomain enumeration using multiple sources', 'brew install subfinder', '-version', 'v?([\\d.]+)', TRUE, 'system', '["A05:2021 - Security Misconfiguration"]', 6),

('FFUF', 'ffuf', 'Fast web fuzzer', 'Directory Enumeration', 'https://github.com/ffuf/ffuf', 'ffuf/ffuf', 'Web fuzzing for directories, parameters, and virtual hosts', 'brew install ffuf', '-V', 'v?([\\d.]+)', FALSE, 'system', '["A01:2021 - Broken Access Control"]', 7),

('Dalfox', 'dalfox', 'Fast XSS parameter analysis and scanner', 'Injection Testing', 'https://github.com/hahwul/dalfox', 'hahwul/dalfox', 'Advanced XSS detection with DOM analysis and WAF bypass', 'brew install dalfox', 'version', 'v?([\\d.]+)', FALSE, 'system', '["A03:2021 - Injection", "A07:2021 - XSS"]', 8),

('Katana', 'katana', 'Next-generation crawling and spidering framework', 'Reconnaissance', 'https://github.com/projectdiscovery/katana', 'projectdiscovery/katana', 'Deep web crawling with JavaScript rendering support', 'brew install katana', '-version', 'v?([\\d.]+)', FALSE, 'system', '["A05:2021 - Security Misconfiguration"]', 9),

('Naabu', 'naabu', 'Fast port scanner written in Go', 'Reconnaissance', 'https://github.com/projectdiscovery/naabu', 'projectdiscovery/naabu', 'Quick port discovery for large-scale scanning', 'brew install naabu', '-version', 'v?([\\d.]+)', FALSE, 'system', '["A05:2021 - Security Misconfiguration"]', 10),

('Testssl.sh', 'testssl.sh', 'SSL/TLS testing tool', 'Cryptography', 'https://testssl.sh', 'drwetter/testssl.sh', 'Comprehensive SSL/TLS configuration analysis', 'brew install testssl', '--version', '([\\d.]+)', FALSE, 'system', '["A02:2021 - Cryptographic Failures"]', 11),

-- Python Tools (venv)
('Httpx', 'httpx', 'Fast HTTP toolkit', 'Reconnaissance', 'https://github.com/projectdiscovery/httpx', 'projectdiscovery/httpx', 'HTTP probing, technology detection, and content discovery', 'pip install httpx', '-version', 'v?([\\d.]+)', TRUE, 'venv', '["A05:2021 - Security Misconfiguration"]', 12),

('Arjun', 'arjun', 'HTTP parameter discovery suite', 'Reconnaissance', 'https://github.com/s0md3v/Arjun', 's0md3v/Arjun', 'Find hidden GET/POST parameters for injection points', 'pip install arjun', '--help', 'arjun', FALSE, 'venv', '["A03:2021 - Injection", "A01:2021 - Broken Access Control"]', 13),

('Ghauri', 'ghauri', 'Advanced SQL injection detection and exploitation tool', 'Injection Testing', 'https://github.com/r0oth3x49/ghauri', 'r0oth3x49/ghauri', 'Alternative to SQLMap with advanced detection techniques', 'pip install git+https://github.com/r0oth3x49/ghauri.git', '--version', 'v?([\\d.]+)', FALSE, 'venv', '["A03:2021 - Injection"]', 14),

('Dirsearch', 'dirsearch', 'Advanced web path brute-forcer', 'Directory Enumeration', 'https://github.com/maurosoria/dirsearch', 'maurosoria/dirsearch', 'Discover hidden directories and files with smart fuzzing', 'pip install dirsearch', '--version', '([\\d.]+)', FALSE, 'venv', '["A01:2021 - Broken Access Control", "A05:2021 - Security Misconfiguration"]', 15),

('Wafw00f', 'wafw00f', 'Web Application Firewall detection tool', 'WAF Detection', 'https://github.com/EnableSecurity/wafw00f', 'EnableSecurity/wafw00f', 'Identify and fingerprint Web Application Firewalls (WAF)', 'pip install wafw00f', '-V', 'v?([\\d.]+)', FALSE, 'venv', '["A05:2021 - Security Misconfiguration"]', 16),

('Commix', 'commix', 'Command injection exploitation tool', 'Injection Testing', 'https://github.com/commixproject/commix', 'commixproject/commix', 'Detect and exploit command injection vulnerabilities', 'pip install commix', '--version', '([\\d.]+)', FALSE, 'venv', '["A03:2021 - Injection"]', 17);

-- Add index for faster lookups
CREATE INDEX idx_securitytool_command ON SecurityTool(command);
CREATE INDEX idx_securitytool_category ON SecurityTool(category);
CREATE INDEX idx_securitytool_active ON SecurityTool(isActive);
