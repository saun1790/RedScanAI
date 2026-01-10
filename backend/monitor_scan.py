#!/usr/bin/env python3
import time
import requests
from datetime import datetime

scan_id = "b5ba07f1-b9e0-4f87-8ad2-b11cc5204702"
url = f"http://localhost:8000/scans/{scan_id}"

print("🔍 MONITORING SCAN")
print(f"Started at: {datetime.now().strftime('%H:%M:%S')}")
print("=" * 60)

last_progress = None
check_count = 0

while True:
    try:
        check_count += 1
        response = requests.get(url, timeout=5)
        data = response.json()
        
        status = data.get('status')
        progress = data.get('progress')
        phase = data.get('current_phase', 'unknown')
        total_vulns = data.get('total_vulnerabilities') or 'N/A'
        
        current_time = datetime.now().strftime('%H:%M:%S')
        
        # Solo mostrar si cambió el progreso
        if progress != last_progress:
            print(f"[{current_time}] Status: {status} | Progress: {progress}% | Phase: {phase} | Vulns: {total_vulns}")
            last_progress = progress
        
        # Check si completó
        if status in ['completed', 'COMPLETED']:
            print()
            print("✅ SCAN COMPLETED!")
            print(f"Total Vulnerabilities: {data.get('total_vulnerabilities')}")
            print(f"Critical: {data.get('criticalCount')}")
            print(f"High: {data.get('highCount')}")
            print(f"Medium: {data.get('mediumCount')}")
            print(f"Low: {data.get('lowCount')}")
            print(f"AI Score: {data.get('ai_validated_score')}")
            break
        
        # Check si falló
        if status in ['failed', 'FAILED']:
            print()
            print("❌ SCAN FAILED!")
            print(f"Error: {data.get('error')}")
            break
        
        # Status cada 5 checks si no hay cambios
        if check_count % 5 == 0:
            print(f"[{current_time}] Still running... {progress}%")
        
        time.sleep(15)
        
    except KeyboardInterrupt:
        print("\n⚠️  Monitoring stopped by user")
        break
    except Exception as e:
        print(f"Error: {e}")
        time.sleep(15)
