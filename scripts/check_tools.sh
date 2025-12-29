#!/bin/bash

# Quick tool verification script for OPT - OpenPenTest
# Works on macOS, Ubuntu, Debian, and Kali Linux

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

echo -e "${CYAN}${BOLD}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}${BOLD}║              OPT - OPENPENTEST - TOOL VERIFICATION                ║${NC}"
echo -e "${CYAN}${BOLD}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Detect OS
if [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macOS"
    TOOLS=("nmap" "nikto" "sqlmap" "gobuster" "wpscan" "whatweb" "wafw00f" "wapiti" "commix" "ffuf" "subfinder" "httpx" "nuclei" "testssl.sh" "sslyze")
else
    OS="Linux"
    TOOLS=("nmap" "nikto" "sqlmap" "dirb" "gobuster" "wpscan" "whatweb" "wafw00f" "wapiti" "commix" "ffuf" "subfinder" "httpx" "nuclei" "testssl.sh" "sslyze")
fi

echo -e "${GREEN}Detected OS: ${BOLD}$OS${NC}"
echo ""
echo -e "${CYAN}═══════════════════════════════════════════════════════════════════${NC}"
echo ""

INSTALLED=0
TOTAL=${#TOOLS[@]}

for tool in "${TOOLS[@]}"; do
    if command -v "$tool" >/dev/null 2>&1; then
        version=$(command -v "$tool")
        echo -e "${GREEN}[✓] ${BOLD}$tool${NC} - $version"
        ((INSTALLED++))
    else
        echo -e "${RED}[✗] ${BOLD}$tool${NC} - NOT INSTALLED"
    fi
done

echo ""
echo -e "${CYAN}═══════════════════════════════════════════════════════════════════${NC}"
PERCENTAGE=$((INSTALLED * 100 / TOTAL))
echo -e "${BOLD}Installed: $INSTALLED/$TOTAL tools ($PERCENTAGE%)${NC}"
echo -e "${CYAN}═══════════════════════════════════════════════════════════════════${NC}"
echo ""

if [ $INSTALLED -ge 10 ]; then
    echo -e "${GREEN}${BOLD}✓ READY! You can run: ./quick_audit.sh${NC}"
else
    echo -e "${YELLOW}${BOLD}! Some tools are missing. Run: ./install_tools.sh${NC}"
fi
echo ""
