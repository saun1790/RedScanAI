#!/bin/bash

# Quick Audit Script
# Simplified wrapper for OPT - OpenPenTest

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

echo -e "${CYAN}${BOLD}"
cat << "EOF"
 ██████╗ ██╗    ██╗ █████╗ ███████╗██████╗      █████╗ ██╗   ██╗██████╗ ██╗████████╗ ██████╗ ██████╗
██╔═══██╗██║    ██║██╔══██╗██╔════╝██╔══██╗    ██╔══██╗██║   ██║██╔══██╗██║╚══██╔══╝██╔═══██╗██╔══██╗
██║   ██║██║ █╗ ██║███████║███████╗██████╔╝    ███████║██║   ██║██║  ██║██║   ██║   ██║   ██║██████╔╝
██║   ██║██║███╗██║██╔══██║╚════██║██╔═══╝     ██╔══██║██║   ██║██║  ██║██║   ██║   ██║   ██║██╔══██╗
╚██████╔╝╚███╔███╔╝██║  ██║███████║██║         ██║  ██║╚██████╔╝██████╔╝██║   ██║   ╚██████╔╝██║  ██║
 ╚═════╝  ╚══╝╚══╝ ╚═╝  ╚═╝╚══════╝╚═╝         ╚═╝  ╚═╝ ╚═════╝ ╚═════╝ ╚═╝   ╚═╝    ╚═════╝ ╚═╝  ╚═╝

                    Professional Web Application Security Testing v2.0
EOF
echo -e "${NC}"

# Check if Python script exists
if [ ! -f "owasp_auditor.py" ]; then
    echo -e "${RED}[!] Error: owasp_auditor.py not found in current directory${NC}"
    echo -e "${YELLOW}[*] Please run this script from the pentest scripts directory${NC}"
    exit 1
fi

# Quick presets
echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║                       QUICK AUDIT PRESETS                         ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${YELLOW}Choose an option:${NC}"
echo ""
echo -e "  ${GREEN}1${NC}) ${BOLD}Full Audit${NC} - Complete OWASP Top 10 scan (recommended)"
echo -e "  ${GREEN}2${NC}) ${BOLD}Quick Scan${NC} - Fast vulnerability assessment"
echo -e "  ${GREEN}3${NC}) ${BOLD}WordPress Audit${NC} - WordPress-specific security test"
echo -e "  ${GREEN}4${NC}) ${BOLD}API Security Test${NC} - API endpoint testing"
echo -e "  ${GREEN}5${NC}) ${BOLD}SSL/TLS Only${NC} - SSL/TLS security assessment"
echo -e "  ${GREEN}6${NC}) ${BOLD}Custom${NC} - Run full auditor interactively"
echo ""

read -p "$(echo -e ${CYAN}Select option [1-6]: ${NC})" option

case $option in
    1)
        echo -e "\n${GREEN}[✓] Selected: Full Audit${NC}\n"
        read -p "$(echo -e ${CYAN}${BOLD}Enter target domain/URL: ${NC})" target

        if [ -z "$target" ]; then
            echo -e "${RED}[!] No target provided${NC}"
            exit 1
        fi

        echo -e "\n${YELLOW}[*] Starting full OWASP Top 10 audit...${NC}\n"
        python3 owasp_auditor.py <<EOF
$target

yes
EOF
        ;;

    2)
        echo -e "\n${GREEN}[✓] Selected: Quick Scan${NC}\n"
        read -p "$(echo -e ${CYAN}${BOLD}Enter target domain/URL: ${NC})" target

        if [ -z "$target" ]; then
            echo -e "${RED}[!] No target provided${NC}"
            exit 1
        fi

        echo -e "\n${YELLOW}[*] Running quick vulnerability scan...${NC}\n"

        # Quick scan using only fast tools
        output_dir="quick_scan_$(date +%Y%m%d_%H%M%S)"
        mkdir -p "$output_dir"

        echo -e "${CYAN}[*] Nmap quick scan...${NC}"
        nmap -F "$target" > "$output_dir/nmap_quick.txt" 2>&1

        echo -e "${CYAN}[*] WhatWeb technology detection...${NC}"
        whatweb -v "$target" > "$output_dir/whatweb.txt" 2>&1

        echo -e "${CYAN}[*] WAF detection...${NC}"
        wafw00f "$target" > "$output_dir/waf.txt" 2>&1 || true

        if [ -f "sql_injection_scanner.py" ]; then
            echo -e "${CYAN}[*] Quick SQL injection check...${NC}"
            python3 sql_injection_scanner.py -u "$target" -o "$output_dir/sqli.json" > "$output_dir/sqli.txt" 2>&1 || true
        fi

        if [ -f "xss_scanner.py" ]; then
            echo -e "${CYAN}[*] Quick XSS check...${NC}"
            python3 xss_scanner.py -u "$target" -o "$output_dir/xss.json" > "$output_dir/xss.txt" 2>&1 || true
        fi

        echo -e "\n${GREEN}[✓] Quick scan complete!${NC}"
        echo -e "${CYAN}Results saved in: $output_dir${NC}\n"
        ;;

    3)
        echo -e "\n${GREEN}[✓] Selected: WordPress Audit${NC}\n"
        read -p "$(echo -e ${CYAN}${BOLD}Enter WordPress site URL: ${NC})" target

        if [ -z "$target" ]; then
            echo -e "${RED}[!] No target provided${NC}"
            exit 1
        fi

        echo -e "\n${YELLOW}[*] Running WordPress security audit...${NC}\n"

        output_dir="wordpress_audit_$(date +%Y%m%d_%H%M%S)"
        mkdir -p "$output_dir"

        if command -v wpscan >/dev/null 2>&1; then
            echo -e "${CYAN}[*] WPScan enumeration...${NC}"
            wpscan --url "$target" --enumerate vp,vt,u --random-user-agent \
                   --format json --output "$output_dir/wpscan.json" \
                   > "$output_dir/wpscan.txt" 2>&1
            echo -e "${GREEN}[✓] WPScan complete${NC}\n"
        else
            echo -e "${YELLOW}[!] WPScan not installed${NC}\n"
        fi

        echo -e "${CYAN}Results: $output_dir${NC}\n"
        ;;

    4)
        echo -e "\n${GREEN}[✓] Selected: API Security Test${NC}\n"
        read -p "$(echo -e ${CYAN}${BOLD}Enter API base URL: ${NC})" target

        if [ -z "$target" ]; then
            echo -e "${RED}[!] No target provided${NC}"
            exit 1
        fi

        output_dir="api_audit_$(date +%Y%m%d_%H%M%S)"
        mkdir -p "$output_dir"

        if [ -f "api_fuzzer.py" ]; then
            echo -e "\n${YELLOW}[*] Running API security tests...${NC}\n"
            python3 api_fuzzer.py -u "$target" --discover \
                    -o "$output_dir/api_fuzzing.json" \
                    > "$output_dir/api_test.txt" 2>&1
            echo -e "${GREEN}[✓] API test complete${NC}\n"
        else
            echo -e "${RED}[!] api_fuzzer.py not found${NC}\n"
        fi

        echo -e "${CYAN}Results: $output_dir${NC}\n"
        ;;

    5)
        echo -e "\n${GREEN}[✓] Selected: SSL/TLS Assessment${NC}\n"
        read -p "$(echo -e ${CYAN}${BOLD}Enter target domain: ${NC})" target

        if [ -z "$target" ]; then
            echo -e "${RED}[!] No target provided${NC}"
            exit 1
        fi

        output_dir="ssl_audit_$(date +%Y%m%d_%H%M%S)"
        mkdir -p "$output_dir"

        if command -v testssl.sh >/dev/null 2>&1; then
            echo -e "\n${YELLOW}[*] Running SSL/TLS security assessment...${NC}\n"
            testssl.sh --fast --jsonfile "$output_dir/testssl.json" "$target" \
                      > "$output_dir/testssl.txt" 2>&1
            echo -e "${GREEN}[✓] SSL/TLS assessment complete${NC}\n"
        elif command -v sslyze >/dev/null 2>&1; then
            echo -e "\n${YELLOW}[*] Running SSLyze assessment...${NC}\n"
            sslyze --regular "$target" > "$output_dir/sslyze.txt" 2>&1
            echo -e "${GREEN}[✓] SSL/TLS assessment complete${NC}\n"
        else
            echo -e "${RED}[!] No SSL testing tools available${NC}\n"
        fi

        echo -e "${CYAN}Results: $output_dir${NC}\n"
        ;;

    6)
        echo -e "\n${GREEN}[✓] Selected: Custom Interactive Audit${NC}\n"
        python3 owasp_auditor.py
        ;;

    *)
        echo -e "${RED}[!] Invalid option${NC}"
        exit 1
        ;;
esac

echo -e "${GREEN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║                    AUDIT COMPLETED                                ║${NC}"
echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""
