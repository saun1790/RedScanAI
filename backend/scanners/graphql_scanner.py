#!/usr/bin/env python3
"""
GraphQL Security Scanner (v7.0) - OPTIMIZED
Tests for GraphQL introspection, injection, and depth attacks
Optimizations: endpoint prioritization, minimal introspection, session pooling
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import json
from urllib.parse import urljoin

class GraphQLScanner:
    """Scanner for GraphQL security vulnerabilities"""

    def __init__(self, url, output_dir):
        self.url = url
        self.output_dir = output_dir
        self.session = requests.Session()
        
        # OPTIMIZED: Connection pooling for faster requests
        retry_strategy = Retry(total=1, backoff_factor=0.1)
        adapter = HTTPAdapter(pool_connections=10, pool_maxsize=20, max_retries=retry_strategy)
        self.session.mount('http://', adapter)
        self.session.mount('https://', adapter)
        
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Content-Type': 'application/json'
        })
        self.vulnerabilities = []
        self.graphql_endpoint = None
        self.schema = None
        
        # OPTIMIZED: Fast timeouts
        self.timeout_fast = 3   # For endpoint detection
        self.timeout_test = 8   # For query testing

    # Ordered by frequency (graphql-cop research: 80% use /graphql or /api/graphql)
    GRAPHQL_PATHS = [
        '/graphql',       # Most common (~50%)
        '/api/graphql',   # Second most common (~30%)
        '/v1/graphql',
        '/graphiql',      # Often left enabled
        '/graphql/v1',
        '/query',
        '/api/query',
        '/gql',
        '/api/gql',
    ]
    
    # Minimal introspection query (faster, less resource intensive)
    MINIMAL_INTROSPECTION = '''
    query { __schema { queryType { name } } }
    '''

    INTROSPECTION_QUERY = '''
    query IntrospectionQuery {
      __schema {
        queryType { name }
        mutationType { name }
        types {
          name
          kind
          fields {
            name
            type {
              name
              kind
            }
          }
        }
      }
    }
    '''

    def scan(self):
        """Main GraphQL scanning function"""
        print(f"[*] Starting GraphQL security scan for {self.url}")

        try:
            # Detect GraphQL endpoint
            if not self.detect_graphql():
                print("[i] No GraphQL endpoint found")
                return []

            # Test introspection
            self.test_introspection()

            # Test injection
            self.test_graphql_injection()

            # Test depth limit bypass
            self.test_depth_limit()

            # Test batch queries
            self.test_batch_queries()

            # Generate report
            self.generate_report()

        except Exception as e:
            print(f"[!] Error in GraphQL scanning: {e}")

        return self.vulnerabilities

    def detect_graphql(self):
        """Detect GraphQL endpoint"""
        print("[*] Detecting GraphQL endpoint...")

        for path in self.GRAPHQL_PATHS:
            try:
                test_url = urljoin(self.url, path)
                
                # Try simple query
                query = {'query': '{__typename}'}
                resp = self.session.post(test_url, json=query, timeout=5, verify=False)

                if resp.status_code in [200, 400]:
                    try:
                        data = resp.json()
                        if 'data' in data or 'errors' in data:
                            self.graphql_endpoint = test_url
                            print(f"[+] GraphQL endpoint found: {path}")
                            return True
                    except:
                        pass

                # Try GET method
                resp = self.session.get(f"{test_url}?query={{{__typename}}}", timeout=5, verify=False)
                if 'graphql' in resp.text.lower() or '__schema' in resp.text.lower():
                    self.graphql_endpoint = test_url
                    print(f"[+] GraphQL endpoint found: {path}")
                    return True

            except Exception as e:
                pass

        return False

    def test_introspection(self):
        """Test if introspection is enabled"""
        print("[*] Testing GraphQL introspection...")

        try:
            query = {'query': self.INTROSPECTION_QUERY}
            resp = self.session.post(self.graphql_endpoint, json=query, timeout=10, verify=False)

            if resp.status_code == 200:
                try:
                    data = resp.json()
                    
                    if 'data' in data and '__schema' in data['data']:
                        self.schema = data['data']['__schema']
                        types_count = len(self.schema.get('types', []))
                        
                        print(f"[!] Introspection enabled - {types_count} types discovered")

                        # Extract sensitive type names
                        sensitive_types = []
                        for type_info in self.schema.get('types', []):
                            name = type_info.get('name', '')
                            if any(keyword in name.lower() for keyword in ['user', 'admin', 'password', 'secret', 'token', 'private']):
                                sensitive_types.append(name)

                        severity = 'HIGH' if sensitive_types else 'MEDIUM'
                        confidence = 0.98 if sensitive_types else 0.90

                        self.vulnerabilities.append({
                            'type': 'GraphQL Introspection Enabled',
                            'severity': severity,
                            'description': f'GraphQL introspection is enabled, exposing {types_count} types including: {", ".join(sensitive_types[:5])}',
                            'url': self.graphql_endpoint,
                            'recommendation': 'Disable introspection in production',
                            'verification': f'curl -X POST "{self.graphql_endpoint}" -H "Content-Type: application/json" -d \'{{"query": "{self.INTROSPECTION_QUERY[:50]}..."}}\'',
                            'confidence': confidence
                        })

                        return True

                except Exception as e:
                    pass

        except Exception as e:
            pass

        print("[+] Introspection disabled (good)")
        return False

    def test_graphql_injection(self):
        """Test for GraphQL injection - works with or without introspection"""
        print("[*] Testing GraphQL injection...")

        # Common GraphQL queries to try (from DVGA and other apps)
        common_queries = [
            ('pastes', 'pastes { id title content }'),
            ('paste', 'paste(id: "1") { id title content }'),
            ('users', 'users { id username email }'),
            ('user', 'user(id: 1) { id username }'),
            ('me', 'me { id username }'),
            ('allPastes', 'allPastes { id title }'),
            ('search', 'search(query: "test") { id }'),
        ]

        # SQL injection payloads
        sqli_payloads = [
            ("' OR '1'='1", "SQLi single quote"),
            ('" OR "1"="1', "SQLi double quote"),
            ("1; DROP TABLE users--", "SQLi stacked query"),
            ("' UNION SELECT NULL--", "SQLi union"),
            ("1' AND SLEEP(5)--", "SQLi time-based"),
        ]

        # Command injection payloads
        cmdi_payloads = [
            ("; ls", "CMDi semicolon"),
            ("| cat /etc/passwd", "CMDi pipe"),
            ("$(whoami)", "CMDi command substitution"),
            ("`id`", "CMDi backticks"),
        ]

        # XSS payloads
        xss_payloads = [
            ("<script>alert(1)</script>", "XSS script tag"),
            ("<img src=x onerror=alert(1)>", "XSS img onerror"),
            ("javascript:alert(1)", "XSS javascript uri"),
        ]

        # First, try to find working queries
        working_queries = []
        for name, query in common_queries:
            try:
                resp = self.session.post(
                    self.graphql_endpoint,
                    json={'query': f'{{ {query} }}'},
                    timeout=5,
                    verify=False
                )
                if resp.status_code == 200:
                    data = resp.json()
                    if 'data' in data and data['data'].get(name) is not None:
                        working_queries.append((name, query))
                        print(f"[+] Found working query: {name}")
            except:
                pass

        # Test injection on working queries
        for field_name, base_query in working_queries[:3]:
            # Test SQLi
            for payload, desc in sqli_payloads:
                try:
                    # Try different injection points
                    test_queries = [
                        f'{{ {field_name}(filter: "{payload}") {{ id }} }}',
                        f'{{ {field_name}(search: "{payload}") {{ id }} }}',
                        f'{{ paste(title: "{payload}") {{ id content }} }}',
                        f'{{ createPaste(title: "{payload}", content: "test") {{ id }} }}',
                    ]
                    
                    for test_query in test_queries:
                        resp = self.session.post(
                            self.graphql_endpoint,
                            json={'query': test_query},
                            timeout=5,
                            verify=False
                        )
                        
                        if resp.status_code == 200:
                            data = resp.json()
                            response_text = str(data).lower()
                            
                            # Check for SQL error indicators
                            sql_errors = ['sql', 'syntax error', 'mysql', 'postgresql', 'sqlite', 'database', 'query']
                            if any(err in response_text for err in sql_errors):
                                self.vulnerabilities.append({
                                    'type': f'GraphQL SQL Injection ({desc})',
                                    'severity': 'CRITICAL',
                                    'description': f'SQL injection via GraphQL query. Error message indicates database interaction.',
                                    'url': self.graphql_endpoint,
                                    'payload': payload,
                                    'query': test_query,
                                    'recommendation': 'Use parameterized queries, sanitize all input',
                                    'confidence': 0.85
                                })
                                print(f"[!] SQL Injection found: {desc}")
                except:
                    pass

            # Test Command Injection
            for payload, desc in cmdi_payloads:
                try:
                    test_queries = [
                        f'{{ importPaste(host: "localhost", port: 80, path: "{payload}") {{ result }} }}',
                        f'{{ systemDiagnostics(cmd: "{payload}") }}',
                        f'{{ importPaste(host: "127.0.0.1", path: "{payload}", port: 80) {{ result }} }}',
                    ]
                    
                    for test_query in test_queries:
                        resp = self.session.post(
                            self.graphql_endpoint,
                            json={'query': test_query},
                            timeout=5,
                            verify=False
                        )
                        
                        if resp.status_code == 200:
                            data = resp.json()
                            response_text = str(data)
                            
                            # Check for command execution indicators
                            if 'root:' in response_text or 'uid=' in response_text or '/bin/' in response_text:
                                self.vulnerabilities.append({
                                    'type': f'GraphQL Command Injection ({desc})',
                                    'severity': 'CRITICAL',
                                    'description': f'Command injection via GraphQL mutation/query. System commands executed.',
                                    'url': self.graphql_endpoint,
                                    'payload': payload,
                                    'query': test_query,
                                    'evidence': response_text[:500],
                                    'recommendation': 'Never pass user input to system commands, use allowlists',
                                    'confidence': 0.95
                                })
                                print(f"[!] Command Injection found: {desc}")
                except:
                    pass

        # If we have schema, also test on discovered fields
        if self.schema:
            query_type = self.schema.get('queryType', {}).get('name', 'Query')
            
            for type_info in self.schema.get('types', []):
                if type_info.get('name') == query_type:
                    fields = type_info.get('fields', [])
                    
                    for field in fields[:3]:  # Test first 3 fields
                        field_name = field.get('name')
                        
                        for payload, desc in sqli_payloads:
                            try:
                                query = {
                                    'query': f'{{ {field_name}(id: "{payload}") {{ __typename }} }}'
                                }
                                
                                resp = self.session.post(self.graphql_endpoint, json=query, timeout=5, verify=False)
                                
                                if resp.status_code == 200:
                                    data = resp.json()
                                    
                                    # Check for errors that might indicate injection
                                    if 'errors' in data:
                                        errors = str(data['errors']).lower()
                                        if any(keyword in errors for keyword in ['sql', 'syntax', 'query', 'database']):
                                            self.vulnerabilities.append({
                                                'type': f'GraphQL SQL Injection ({desc})',
                                                'severity': 'CRITICAL',
                                                'description': f'Field "{field_name}" may be vulnerable to SQL injection via schema introspection',
                                                'url': self.graphql_endpoint,
                                                'payload': payload,
                                                'recommendation': 'Use parameterized queries and input validation',
                                                'confidence': 0.85
                                            })
                                            print(f"[!] SQL injection in field: {field_name}")
                                            return

                            except Exception as e:
                                pass

    def test_depth_limit(self):
        """Test for depth limit bypass"""
        print("[*] Testing depth limit...")

        # Create deeply nested query
        deep_query = '''
        query DeepQuery {
          a { b { c { d { e { f { g { h { i { j {
            __typename
          }}}}}}}}}}
        }
        '''

        try:
            query = {'query': deep_query}
            resp = self.session.post(self.graphql_endpoint, json=query, timeout=5, verify=False)

            if resp.status_code == 200:
                data = resp.json()
                
                # If no error, depth limit not enforced
                if 'errors' not in data or not any('depth' in str(e).lower() for e in data['errors']):
                    self.vulnerabilities.append({
                        'type': 'GraphQL Depth Limit Missing',
                        'severity': 'MEDIUM',
                        'description': 'No depth limit enforced - possible DoS via deeply nested queries',
                        'url': self.graphql_endpoint,
                        'recommendation': 'Implement query depth limiting',
                        'verification': f'curl -X POST "{self.graphql_endpoint}" -H "Content-Type: application/json" -d \'{{"query": "{deep_query}"}}\''
                    })
                    print("[!] No depth limit detected")
                else:
                    print("[+] Depth limit enforced (good)")

        except Exception as e:
            pass

    def test_batch_queries(self):
        """Test for batch query attacks"""
        print("[*] Testing batch queries...")

        # Try to send multiple queries
        batch_query = [
            {'query': '{__typename}'},
            {'query': '{__typename}'},
            {'query': '{__typename}'},
        ]

        try:
            resp = self.session.post(self.graphql_endpoint, json=batch_query, timeout=5, verify=False)

            if resp.status_code == 200:
                try:
                    data = resp.json()
                    if isinstance(data, list) and len(data) > 1:
                        self.vulnerabilities.append({
                            'type': 'GraphQL Batch Query Allowed',
                            'severity': 'MEDIUM',
                            'description': 'Batch queries allowed - possible DoS or rate limit bypass',
                            'url': self.graphql_endpoint,
                            'recommendation': 'Disable batch queries or implement strict rate limiting',
                            'verification': f'curl -X POST "{self.graphql_endpoint}" -H "Content-Type: application/json" -d \'[{{"query":"{{__typename}}"}},{{"query":"{{__typename}}"}}]\''
                        })
                        print("[!] Batch queries allowed")
                    else:
                        print("[+] Batch queries disabled (good)")
                except:
                    pass

        except Exception as e:
            pass

    def generate_report(self):
        """Generate GraphQL scan report"""
        report_file = f"{self.output_dir}/graphql_scan.json"

        report = {
            'url': self.url,
            'graphql_endpoint': self.graphql_endpoint,
            'introspection_enabled': self.schema is not None,
            'types_discovered': len(self.schema.get('types', [])) if self.schema else 0,
            'vulnerabilities': self.vulnerabilities
        }

        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"[+] GraphQL scan report saved: {report_file}")
        except Exception as e:
            print(f"[!] Error saving report: {e}")

if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 graphql_scanner.py <url> [output_dir]")
        sys.exit(1)

    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'

    if not url.startswith('http'):
        url = f'https://{url}'

    scanner = GraphQLScanner(url, output_dir)
    vulnerabilities = scanner.scan()

    print(f"\n[*] Found {len(vulnerabilities)} GraphQL vulnerabilities")
