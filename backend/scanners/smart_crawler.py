#!/usr/bin/env python3
"""
Smart Crawler for Injection Point Discovery
Finds forms, parameters, and inputs BEFORE running SQLMap
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, parse_qs, urlencode
import time
import re
from collections import defaultdict


class SmartCrawler:
    """Intelligent crawler to find SQL injection entry points"""

    def __init__(self, base_url, max_pages=50, timeout=10):
        self.base_url = base_url.rstrip('/')
        self.domain = urlparse(base_url).netloc
        self.max_pages = max_pages
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

        self.visited_urls = set()
        self.injection_points = []
        self.forms = []
        self.urls_with_params = []

    def crawl(self):
        """Main crawling function"""
        print(f"[*] Smart crawling {self.base_url} to find injection points...")
        print(f"    Max pages: {self.max_pages}")

        try:
            self._crawl_recursive(self.base_url, depth=0, max_depth=3)
            self._analyze_findings()
            self._prioritize_targets()

            print(f"\n[+] Crawling completed!")
            print(f"    Pages visited: {len(self.visited_urls)}")
            print(f"    Forms found: {len(self.forms)}")
            print(f"    URLs with params: {len(self.urls_with_params)}")
            print(f"    Total injection points: {len(self.injection_points)}")

        except Exception as e:
            print(f"[!] Crawling error: {e}")

        return self.injection_points

    def _crawl_recursive(self, url, depth, max_depth):
        """Recursively crawl pages"""

        # Stop conditions
        if depth > max_depth or len(self.visited_urls) >= self.max_pages:
            return

        if url in self.visited_urls:
            return

        # Only crawl same domain
        if urlparse(url).netloc != self.domain:
            return

        # Skip non-HTML resources
        if any(url.lower().endswith(ext) for ext in ['.jpg', '.png', '.gif', '.css', '.js', '.pdf', '.zip']):
            return

        self.visited_urls.add(url)

        try:
            print(f"[{len(self.visited_urls)}/{self.max_pages}] Crawling: {url[:80]}")

            response = self.session.get(url, timeout=self.timeout, verify=False, allow_redirects=True)

            if response.status_code != 200:
                return

            if 'text/html' not in response.headers.get('Content-Type', ''):
                return

            # Parse page
            soup = BeautifulSoup(response.text, 'html.parser')

            # Extract forms
            self._extract_forms(url, soup)

            # Extract URLs with parameters
            self._extract_parametrized_urls(url, soup)

            # Find links to crawl
            links = soup.find_all('a', href=True)
            for link in links[:20]:  # Limit links per page
                next_url = urljoin(url, link['href'])
                # Remove fragment
                next_url = next_url.split('#')[0]
                time.sleep(0.1)  # Be polite
                self._crawl_recursive(next_url, depth + 1, max_depth)

        except requests.Timeout:
            print(f"[!] Timeout on {url}")
        except Exception as e:
            print(f"[!] Error crawling {url}: {str(e)[:50]}")

    def _extract_forms(self, page_url, soup):
        """Extract all forms from page"""

        forms = soup.find_all('form')

        for form in forms:
            form_data = {
                'page_url': page_url,
                'action': urljoin(page_url, form.get('action', page_url)),
                'method': form.get('method', 'GET').upper(),
                'inputs': [],
                'priority': 'UNKNOWN'
            }

            # Extract all inputs
            inputs = form.find_all(['input', 'select', 'textarea'])
            for inp in inputs:
                input_type = inp.get('type', 'text').lower()
                input_name = inp.get('name', '')

                if input_name:  # Only if has name attribute
                    form_data['inputs'].append({
                        'name': input_name,
                        'type': input_type,
                        'value': inp.get('value', '')
                    })

            # Classify form priority
            form_data['priority'] = self._classify_form_priority(form_data)

            if form_data['inputs']:  # Only save forms with inputs
                self.forms.append(form_data)
                print(f"    [FORM] {form_data['method']} {form_data['action'][:60]} - {len(form_data['inputs'])} inputs - Priority: {form_data['priority']}")

    def _classify_form_priority(self, form_data):
        """Classify form by SQL injection probability"""

        action = form_data['action'].lower()
        input_names = [inp['name'].lower() for inp in form_data['inputs']]
        all_text = action + ' ' + ' '.join(input_names)

        # HIGH priority: Login, search, admin
        if any(keyword in all_text for keyword in ['login', 'user', 'pass', 'auth', 'signin', 'admin']):
            return 'HIGH'

        # HIGH priority: Search, query
        if any(keyword in all_text for keyword in ['search', 'query', 'q=', 'buscar', 'find']):
            return 'HIGH'

        # MEDIUM priority: ID, page, view parameters
        if any(keyword in all_text for keyword in ['id', 'page', 'view', 'show', 'detail', 'product', 'item']):
            return 'MEDIUM'

        # MEDIUM priority: Comment, post forms
        if any(keyword in all_text for keyword in ['comment', 'post', 'message', 'feedback']):
            return 'MEDIUM'

        # LOW priority: Contact, newsletter
        if any(keyword in all_text for keyword in ['contact', 'email', 'newsletter', 'subscribe']):
            return 'LOW'

        return 'LOW'

    def _extract_parametrized_urls(self, page_url, soup):
        """Find URLs with GET parameters"""

        # Find all links with query parameters
        links = soup.find_all('a', href=True)

        for link in links:
            href = link['href']
            full_url = urljoin(page_url, href)

            # Only same domain
            if urlparse(full_url).netloc != self.domain:
                continue

            parsed = urlparse(full_url)

            # Has query parameters?
            if parsed.query:
                params = parse_qs(parsed.query)

                # Priority classification
                priority = self._classify_url_priority(full_url, params)

                url_data = {
                    'url': full_url,
                    'base_url': f"{parsed.scheme}://{parsed.netloc}{parsed.path}",
                    'params': list(params.keys()),
                    'priority': priority,
                    'method': 'GET'
                }

                # Avoid duplicates
                if url_data not in self.urls_with_params:
                    self.urls_with_params.append(url_data)
                    print(f"    [URL] {full_url[:70]} - Params: {params.keys()} - Priority: {priority}")

    def _classify_url_priority(self, url, params):
        """Classify URL by SQL injection probability"""

        url_lower = url.lower()
        param_names = ' '.join([k.lower() for k in params.keys()])

        # HIGH: id, page, view, product, item, user
        if any(p in param_names for p in ['id', 'userid', 'productid', 'itemid', 'page', 'view']):
            return 'HIGH'

        # HIGH: search, query, q
        if any(p in param_names for p in ['search', 'query', 'q', 's', 'buscar']):
            return 'HIGH'

        # MEDIUM: cat, category, type, filter
        if any(p in param_names for p in ['cat', 'category', 'type', 'filter', 'sort']):
            return 'MEDIUM'

        # MEDIUM: article, post, news
        if any(keyword in url_lower for keyword in ['article', 'post', 'news', 'blog']):
            return 'MEDIUM'

        return 'LOW'

    def _analyze_findings(self):
        """Analyze all findings and create injection points"""

        # Process forms
        for form in self.forms:
            for input_field in form['inputs']:
                # Skip certain input types
                if input_field['type'] in ['submit', 'button', 'reset', 'image', 'file']:
                    continue

                injection_point = {
                    'type': 'FORM',
                    'url': form['action'],
                    'method': form['method'],
                    'parameter': input_field['name'],
                    'input_type': input_field['type'],
                    'priority': form['priority'],
                    'found_on': form['page_url']
                }

                self.injection_points.append(injection_point)

        # Process parametrized URLs
        for url_data in self.urls_with_params:
            for param in url_data['params']:
                injection_point = {
                    'type': 'URL_PARAM',
                    'url': url_data['base_url'],
                    'method': 'GET',
                    'parameter': param,
                    'input_type': 'query_string',
                    'priority': url_data['priority'],
                    'found_on': url_data['url']
                }

                self.injection_points.append(injection_point)

    def _prioritize_targets(self):
        """Sort injection points by priority"""

        priority_order = {'HIGH': 0, 'MEDIUM': 1, 'LOW': 2}

        self.injection_points.sort(
            key=lambda x: (priority_order.get(x['priority'], 3), x['url'])
        )

    def get_top_targets(self, limit=10):
        """Get top N most promising injection points"""

        return self.injection_points[:limit]

    def export_to_dict(self):
        """Export findings to dictionary"""

        return {
            'base_url': self.base_url,
            'pages_crawled': len(self.visited_urls),
            'forms_found': len(self.forms),
            'urls_with_params': len(self.urls_with_params),
            'total_injection_points': len(self.injection_points),
            'injection_points': self.injection_points,
            'summary': {
                'HIGH': len([p for p in self.injection_points if p['priority'] == 'HIGH']),
                'MEDIUM': len([p for p in self.injection_points if p['priority'] == 'MEDIUM']),
                'LOW': len([p for p in self.injection_points if p['priority'] == 'LOW'])
            }
        }


if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 smart_crawler.py <url>")
        sys.exit(1)

    url = sys.argv[1]
    if not url.startswith('http'):
        url = f'https://{url}'

    crawler = SmartCrawler(url, max_pages=30)
    injection_points = crawler.crawl()

    print("\n" + "="*70)
    print("TOP INJECTION TARGETS:")
    print("="*70)

    top_targets = crawler.get_top_targets(10)
    for i, target in enumerate(top_targets, 1):
        print(f"\n{i}. [{target['priority']:6}] {target['type']}")
        print(f"   URL: {target['url']}")
        print(f"   Method: {target['method']} | Parameter: {target['parameter']}")

    print(f"\n\nTotal targets ready for SQLMap: {len(injection_points)}")
