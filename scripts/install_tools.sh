#!/bin/bash

# OPT - OpenPenTest - Tool Installation Script
# Compatible with macOS, Ubuntu, Debian, Rocky Linux, and Kali Linux

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

echo -e "${CYAN}${BOLD}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}${BOLD}║         OPT - OPENPENTEST - TOOL INSTALLATION SCRIPT             ║${NC}"
echo -e "${CYAN}${BOLD}║       macOS | Ubuntu | Debian | Rocky Linux | Kali Linux          ║${NC}"
echo -e "${CYAN}${BOLD}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Detect Operating System
detect_os() {
    if [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macos"
        OS_NAME="macOS"
        PKG_MGR="brew"
    elif [ -f /etc/os-release ]; then
        . /etc/os-release
        case $ID in
            kali)
                OS="kali"
                OS_NAME="Kali Linux"
                PKG_MGR="apt"
                ;;
            ubuntu)
                OS="ubuntu"
                OS_NAME="Ubuntu"
                PKG_MGR="apt"
                ;;
            debian)
                OS="debian"
                OS_NAME="Debian"
                PKG_MGR="apt"
                ;;
            rocky)
                OS="rocky"
                OS_NAME="Rocky Linux"
                PKG_MGR="dnf"
                ;;
            rhel)
                OS="rhel"
                OS_NAME="Red Hat Enterprise Linux"
                PKG_MGR="dnf"
                ;;
            centos)
                OS="centos"
                OS_NAME="CentOS"
                PKG_MGR="dnf"
                ;;
            *)
                OS="linux"
                OS_NAME="Linux ($ID)"
                PKG_MGR="unknown"
                ;;
        esac
    else
        OS="unknown"
        OS_NAME="Unknown"
        PKG_MGR="unknown"
    fi
}

detect_os
echo -e "${GREEN}[✓] Detected OS: ${BOLD}$OS_NAME${NC}"
echo ""

# Detect backend venv for Python tool installation
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
BACKEND_VENV="$PROJECT_DIR/backend/venv"
USE_VENV=false

if [ -f "$BACKEND_VENV/bin/pip" ]; then
    USE_VENV=true
    PIP_CMD="$BACKEND_VENV/bin/pip"
    echo -e "${GREEN}[✓] Backend venv detected - Python tools will be installed there${NC}"
else
    PIP_CMD="pip3"
    echo -e "${YELLOW}[!] No venv detected - Python tools will be installed globally${NC}"
    echo -e "${CYAN}    Recommended: Create venv first with 'python3 -m venv backend/venv'${NC}"
fi
echo ""

# Check if Homebrew is installed on macOS
if [ "$OS" = "macos" ]; then
    if ! command -v brew >/dev/null 2>&1; then
        echo -e "${RED}[✗] Homebrew not found!${NC}"
        echo -e "${YELLOW}[*] Please install Homebrew first:${NC}"
        echo -e "${CYAN}    /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\"${NC}"
        exit 1
    fi
    echo -e "${GREEN}[✓] Homebrew found${NC}"
    echo ""
fi

# Check for sudo on Linux
if [[ "$PKG_MGR" =~ ^(apt|dnf)$ ]]; then
    if ! command -v sudo >/dev/null 2>&1; then
        echo -e "${RED}[✗] sudo not found! Please install sudo or run as root${NC}"
        exit 1
    fi
fi

# Install EPEL repository for Rocky/RHEL/CentOS
if [[ "$PKG_MGR" == "dnf" ]]; then
    echo -e "${YELLOW}[*] Enabling EPEL repository...${NC}"
    sudo dnf install -y epel-release >/dev/null 2>&1
    echo -e "${GREEN}[✓] EPEL enabled${NC}"
    echo ""
fi

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to install package with OS-specific commands
install_package() {
    local package=$1
    local apt_cmd=$2
    local dnf_cmd=$3
    local brew_cmd=$4

    if command_exists "$package"; then
        echo -e "${GREEN}[✓] $package${NC} - already installed"
        return 0
    fi

    echo -e "${YELLOW}[*] Installing $package...${NC}"

    if [ "$PKG_MGR" = "brew" ]; then
        if [ -n "$brew_cmd" ]; then
            eval "$brew_cmd" 2>&1 | grep -v "Warning:" || true
        else
            brew install "$package" 2>&1 | grep -v "Warning:" || true
        fi
    elif [ "$PKG_MGR" = "dnf" ]; then
        # Rocky Linux / RHEL / CentOS
        if [ -n "$dnf_cmd" ]; then
            eval "$dnf_cmd" >/dev/null 2>&1 || true
        else
            sudo dnf install -y "$package" >/dev/null 2>&1 || true
        fi
    else
        # Debian-based (Ubuntu, Debian, Kali)
        if [ -n "$apt_cmd" ]; then
            eval "$apt_cmd" >/dev/null 2>&1 || true
        else
            sudo apt install -y "$package" >/dev/null 2>&1 || true
        fi
    fi

    if command_exists "$package"; then
        echo -e "${GREEN}[✓] $package${NC} - installed successfully"
        return 0
    else
        echo -e "${RED}[✗] $package${NC} - installation failed"
        return 1
    fi
}

# Update package lists
echo -e "${CYAN}[*] Updating package manager...${NC}"
if [ "$PKG_MGR" = "brew" ]; then
    brew update >/dev/null 2>&1
    echo -e "${GREEN}[✓] Homebrew updated${NC}"
elif [ "$PKG_MGR" = "dnf" ]; then
    sudo dnf check-update -q >/dev/null 2>&1 || true
    echo -e "${GREEN}[✓] DNF updated${NC}"
else
    sudo apt update -qq
    echo -e "${GREEN}[✓] APT updated${NC}"
fi
echo ""

# Install core tools
echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║                    INSTALLING CORE TOOLS                          ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Nmap
install_package "nmap" "sudo apt install -y nmap" "sudo dnf install -y nmap" "brew install nmap"

# Nikto
install_package "nikto" "sudo apt install -y nikto" "sudo dnf install -y nikto" "brew install nikto"

# SQLMap
install_package "sqlmap" "sudo apt install -y sqlmap" "sudo dnf install -y sqlmap" "brew install sqlmap"

# Gobuster
install_package "gobuster" "sudo apt install -y gobuster" "sudo dnf install -y gobuster" "brew install gobuster"

# WPScan (Ruby-based, different install methods)
if ! command_exists "wpscan"; then
    echo -e "${YELLOW}[*] Installing wpscan...${NC}"
    if [ "$PKG_MGR" = "brew" ]; then
        brew install wpscan 2>&1 | grep -v "Warning:" || {
            echo -e "${YELLOW}[*] Trying gem install...${NC}"
            gem install wpscan 2>/dev/null || echo -e "${RED}[✗] wpscan - installation failed${NC}"
        }
    else
        # Install Ruby first
        if [ "$PKG_MGR" = "dnf" ]; then
            sudo dnf install -y ruby ruby-devel >/dev/null 2>&1
        else
            sudo apt install -y ruby ruby-dev >/dev/null 2>&1
        fi
        sudo gem install wpscan 2>/dev/null || echo -e "${RED}[✗] wpscan - installation failed${NC}"
    fi
    if command_exists "wpscan"; then
        echo -e "${GREEN}[✓] wpscan${NC} - installed successfully"
    fi
fi

# WhatWeb (GitHub-based on macOS, package on Linux)
if ! command_exists "whatweb"; then
    echo -e "${YELLOW}[*] Installing whatweb...${NC}"
    if [ "$PKG_MGR" = "brew" ]; then
        brew install whatweb 2>&1 | grep -v "Warning:" || {
            echo -e "${YELLOW}[!] whatweb not available in Homebrew${NC}"
        }
    elif [ "$PKG_MGR" = "dnf" ]; then
        sudo dnf install -y whatweb >/dev/null 2>&1
    else
        sudo apt install -y whatweb >/dev/null 2>&1
    fi
    if command_exists "whatweb"; then
        echo -e "${GREEN}[✓] whatweb${NC} - installed successfully"
    else
        echo -e "${RED}[✗] whatweb${NC} - installation failed (use httpx as alternative)"
    fi
fi

# Wafw00f (Python-based)
if ! command_exists "wafw00f"; then
    echo -e "${YELLOW}[*] Installing wafw00f...${NC}"
    $PIP_CMD install wafw00f >/dev/null 2>&1 || {
        if [ "$PKG_MGR" = "dnf" ]; then
            sudo dnf install -y wafw00f >/dev/null 2>&1 || true
        elif [ "$PKG_MGR" = "apt" ]; then
            sudo apt install -y wafw00f >/dev/null 2>&1 || true
        fi
    }
    if command_exists "wafw00f"; then
        echo -e "${GREEN}[✓] wafw00f${NC} - installed successfully"
    else
        echo -e "${RED}[✗] wafw00f${NC} - installation failed"
    fi
fi

# Wapiti (Python-based)
if ! command_exists "wapiti"; then
    echo -e "${YELLOW}[*] Installing wapiti...${NC}"
    $PIP_CMD install wapiti3 >/dev/null 2>&1 || {
        if [ "$PKG_MGR" = "dnf" ]; then
            sudo dnf install -y wapiti >/dev/null 2>&1 || true
        elif [ "$PKG_MGR" = "apt" ]; then
            sudo apt install -y wapiti >/dev/null 2>&1 || true
        fi
    }
    if command_exists "wapiti"; then
        echo -e "${GREEN}[✓] wapiti${NC} - installed successfully"
    else
        echo -e "${YELLOW}[!] wapiti${NC} - installation failed (optional)"
    fi
fi

# Commix (Python-based)
if ! command_exists "commix"; then
    echo -e "${YELLOW}[*] Installing commix...${NC}"
    $PIP_CMD install commix >/dev/null 2>&1 || {
        if [ "$PKG_MGR" = "dnf" ]; then
            sudo dnf install -y commix >/dev/null 2>&1 || true
        elif [ "$PKG_MGR" = "apt" ]; then
            sudo apt install -y commix >/dev/null 2>&1 || true
        fi
    }
    if command_exists "commix"; then
        echo -e "${GREEN}[✓] commix${NC} - installed successfully"
    else
        echo -e "${RED}[✗] commix${NC} - installation failed"
    fi
fi

# Dirb (Linux only, use Gobuster on macOS)
if [ "$PKG_MGR" != "brew" ]; then
    install_package "dirb" "sudo apt install -y dirb" "sudo dnf install -y dirb" ""
else
    echo -e "${YELLOW}[!] dirb${NC} - not available on macOS (use gobuster instead)"
fi

echo ""
echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║                  INSTALLING ADVANCED TOOLS                        ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# FFUF
if ! command_exists "ffuf"; then
    echo -e "${YELLOW}[*] Installing ffuf...${NC}"
    if [ "$PKG_MGR" = "brew" ]; then
        brew install ffuf 2>&1 | grep -v "Warning:"
    elif [ "$PKG_MGR" = "dnf" ]; then
        sudo dnf install -y ffuf >/dev/null 2>&1 || {
            echo -e "${YELLOW}[*] Downloading ffuf binary...${NC}"
            wget -q https://github.com/ffuf/ffuf/releases/latest/download/ffuf_2.1.0_linux_amd64.tar.gz
            tar -xzf ffuf_2.1.0_linux_amd64.tar.gz
            sudo mv ffuf /usr/local/bin/
            rm ffuf_2.1.0_linux_amd64.tar.gz
        }
    else
        sudo apt install -y ffuf >/dev/null 2>&1 || {
            echo -e "${YELLOW}[*] Downloading ffuf binary...${NC}"
            wget -q https://github.com/ffuf/ffuf/releases/latest/download/ffuf_2.1.0_linux_amd64.tar.gz
            tar -xzf ffuf_2.1.0_linux_amd64.tar.gz
            sudo mv ffuf /usr/local/bin/
            rm ffuf_2.1.0_linux_amd64.tar.gz
        }
    fi
    if command_exists "ffuf"; then
        echo -e "${GREEN}[✓] ffuf${NC} - installed successfully"
    else
        echo -e "${RED}[✗] ffuf${NC} - installation failed"
    fi
fi

# Subfinder (Go-based - download binary for production)
install_go_binary() {
    local name=$1
    local repo=$2
    local binary_name=$3
    
    echo -e "${YELLOW}[*] Installing $name from GitHub releases...${NC}"
    
    # Detect architecture
    ARCH=$(uname -m)
    case $ARCH in
        x86_64) ARCH="amd64" ;;
        aarch64|arm64) ARCH="arm64" ;;
        *) echo -e "${RED}[✗] Unsupported architecture: $ARCH${NC}"; return 1 ;;
    esac
    
    # Detect OS
    OS_TYPE=$(uname -s | tr '[:upper:]' '[:lower:]')
    
    # Get latest version from GitHub API
    LATEST=$(curl -sL "https://api.github.com/repos/$repo/releases/latest" | grep '"tag_name"' | sed -E 's/.*"v?([^"]+)".*/\1/' | head -1)
    
    if [ -z "$LATEST" ]; then
        echo -e "${RED}[✗] Could not fetch latest version for $name${NC}"
        return 1
    fi
    
    echo -e "${CYAN}[*] Latest version: v$LATEST${NC}"
    
    # Download binary
    DOWNLOAD_URL="https://github.com/$repo/releases/download/v${LATEST}/${binary_name}_${LATEST}_${OS_TYPE}_${ARCH}.zip"
    
    cd /tmp
    curl -sLO "$DOWNLOAD_URL" 2>/dev/null
    
    if [ -f "${binary_name}_${LATEST}_${OS_TYPE}_${ARCH}.zip" ]; then
        unzip -q -o "${binary_name}_${LATEST}_${OS_TYPE}_${ARCH}.zip" -d /tmp 2>/dev/null
        if [ -f "/tmp/$binary_name" ]; then
            sudo mv "/tmp/$binary_name" /usr/local/bin/
            sudo chmod +x "/usr/local/bin/$binary_name"
            rm -f "${binary_name}_${LATEST}_${OS_TYPE}_${ARCH}.zip" 2>/dev/null
            echo -e "${GREEN}[✓] $name${NC} - installed to /usr/local/bin/$binary_name"
            return 0
        fi
    fi
    
    echo -e "${RED}[✗] $name - binary download failed${NC}"
    return 1
}

if ! command_exists "subfinder"; then
    echo -e "${YELLOW}[*] Installing subfinder...${NC}"
    if [ "$PKG_MGR" = "brew" ]; then
        brew install subfinder 2>&1 | grep -v "Warning:"
    else
        # Try package manager first, then download binary
        if [ "$PKG_MGR" = "dnf" ]; then
            sudo dnf install -y subfinder >/dev/null 2>&1 || install_go_binary "subfinder" "projectdiscovery/subfinder" "subfinder"
        else
            sudo apt install -y subfinder >/dev/null 2>&1 || install_go_binary "subfinder" "projectdiscovery/subfinder" "subfinder"
        fi
    fi
    if command_exists "subfinder"; then
        echo -e "${GREEN}[✓] subfinder${NC} - installed successfully"
    else
        echo -e "${YELLOW}[!] subfinder${NC} - installation failed (optional)"
    fi
fi

# Httpx (Go-based - download binary for production)
if ! command_exists "httpx"; then
    echo -e "${YELLOW}[*] Installing httpx...${NC}"
    if [ "$PKG_MGR" = "brew" ]; then
        brew install httpx 2>&1 | grep -v "Warning:"
    else
        # Try package manager first, then download binary
        if [ "$PKG_MGR" = "dnf" ]; then
            sudo dnf install -y httpx >/dev/null 2>&1 || install_go_binary "httpx" "projectdiscovery/httpx" "httpx"
        else
            sudo apt install -y httpx >/dev/null 2>&1 || install_go_binary "httpx" "projectdiscovery/httpx" "httpx"
        fi
    fi
    if command_exists "httpx"; then
        echo -e "${GREEN}[✓] httpx${NC} - installed successfully"
    else
        echo -e "${YELLOW}[!] httpx${NC} - installation failed (optional)"
    fi
fi

# Nuclei (Go-based - download binary for production)
if ! command_exists "nuclei"; then
    echo -e "${YELLOW}[*] Installing nuclei...${NC}"
    if [ "$PKG_MGR" = "brew" ]; then
        brew install nuclei 2>&1 | grep -v "Warning:"
    else
        # Try package manager first, then download binary
        if [ "$PKG_MGR" = "dnf" ]; then
            sudo dnf install -y nuclei >/dev/null 2>&1 || install_go_binary "nuclei" "projectdiscovery/nuclei" "nuclei"
        else
            sudo apt install -y nuclei >/dev/null 2>&1 || install_go_binary "nuclei" "projectdiscovery/nuclei" "nuclei"
        fi
    fi
    # Update nuclei templates
    if command_exists "nuclei"; then
        echo -e "${YELLOW}[*] Updating nuclei templates...${NC}"
        nuclei -update-templates >/dev/null 2>&1 && echo -e "${GREEN}[✓] Nuclei templates updated${NC}"
    fi
    if command_exists "nuclei"; then
        echo -e "${GREEN}[✓] nuclei${NC} - installed successfully"
    else
        echo -e "${RED}[✗] nuclei${NC} - installation failed"
    fi
fi

# TestSSL.sh (Shell script - works on all platforms)
if ! command_exists "testssl.sh"; then
    echo -e "${YELLOW}[*] Installing testssl.sh...${NC}"
    git clone --depth 1 https://github.com/drwetter/testssl.sh.git /tmp/testssl 2>/dev/null || {
        echo -e "${RED}[✗] testssl.sh${NC} - git clone failed"
    }
    if [ -d "/tmp/testssl" ]; then
        if [ "$PKG_MGR" = "brew" ]; then
            sudo cp /tmp/testssl/testssl.sh /usr/local/bin/ 2>/dev/null || cp /tmp/testssl/testssl.sh ~/bin/
            sudo chmod +x /usr/local/bin/testssl.sh 2>/dev/null || chmod +x ~/bin/testssl.sh
        else
            sudo cp /tmp/testssl/testssl.sh /usr/local/bin/
            sudo chmod +x /usr/local/bin/testssl.sh
        fi
        rm -rf /tmp/testssl
    fi
    if command_exists "testssl.sh"; then
        echo -e "${GREEN}[✓] testssl.sh${NC} - installed successfully"
    else
        echo -e "${YELLOW}[!] testssl.sh${NC} - installation failed (use sslyze instead)"
    fi
fi

# SSLyze (Python-based)
if ! command_exists "sslyze"; then
    echo -e "${YELLOW}[*] Installing sslyze...${NC}"
    $PIP_CMD install --upgrade sslyze >/dev/null 2>&1
    if command_exists "sslyze"; then
        echo -e "${GREEN}[✓] sslyze${NC} - installed successfully"
    else
        echo -e "${RED}[✗] sslyze${NC} - installation failed"
    fi
fi

echo ""
echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║           INSTALLING TOP SECURITY TOOLS (WebHackersWeapons)       ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Dalfox - Advanced XSS Scanner (Go-based)
if ! command_exists "dalfox"; then
    echo -e "${YELLOW}[*] Installing dalfox (XSS scanner)...${NC}"
    if [ "$PKG_MGR" = "brew" ]; then
        brew install dalfox 2>&1 | grep -v "Warning:" || install_go_binary "dalfox" "hahwul/dalfox" "dalfox"
    else
        install_go_binary "dalfox" "hahwul/dalfox" "dalfox"
    fi
    if command_exists "dalfox"; then
        echo -e "${GREEN}[✓] dalfox${NC} - installed successfully"
    else
        echo -e "${YELLOW}[!] dalfox${NC} - installation failed (optional - XSS scanner)"
    fi
fi

# Katana - Next-Gen Web Crawler (Go-based)
if ! command_exists "katana"; then
    echo -e "${YELLOW}[*] Installing katana (web crawler)...${NC}"
    if [ "$PKG_MGR" = "brew" ]; then
        brew install katana 2>&1 | grep -v "Warning:" || install_go_binary "katana" "projectdiscovery/katana" "katana"
    else
        install_go_binary "katana" "projectdiscovery/katana" "katana"
    fi
    if command_exists "katana"; then
        echo -e "${GREEN}[✓] katana${NC} - installed successfully"
    else
        echo -e "${YELLOW}[!] katana${NC} - installation failed (optional - web crawler)"
    fi
fi

# Naabu - Fast Port Scanner (Go-based)
if ! command_exists "naabu"; then
    echo -e "${YELLOW}[*] Installing naabu (port scanner)...${NC}"
    if [ "$PKG_MGR" = "brew" ]; then
        brew install naabu 2>&1 | grep -v "Warning:" || install_go_binary "naabu" "projectdiscovery/naabu" "naabu"
    else
        install_go_binary "naabu" "projectdiscovery/naabu" "naabu"
    fi
    if command_exists "naabu"; then
        echo -e "${GREEN}[✓] naabu${NC} - installed successfully"
    else
        echo -e "${YELLOW}[!] naabu${NC} - installation failed (optional - port scanner)"
    fi
fi

# Arjun - Parameter Discovery (Python-based)
if ! command_exists "arjun" && [ "$USE_VENV" = true ]; then
    echo -e "${YELLOW}[*] Installing arjun (parameter discovery)...${NC}"
    $PIP_CMD install arjun >/dev/null 2>&1
    if [ -f "$BACKEND_VENV/bin/arjun" ]; then
        echo -e "${GREEN}[✓] arjun${NC} - installed successfully (in venv)"
    else
        echo -e "${YELLOW}[!] arjun${NC} - installation failed (optional - param discovery)"
    fi
elif ! command_exists "arjun"; then
    echo -e "${YELLOW}[*] Installing arjun (parameter discovery)...${NC}"
    $PIP_CMD install arjun >/dev/null 2>&1
    if command_exists "arjun"; then
        echo -e "${GREEN}[✓] arjun${NC} - installed successfully"
    else
        echo -e "${YELLOW}[!] arjun${NC} - installation failed (optional - param discovery)"
    fi
fi

# Ghauri - Advanced SQLi Scanner (Python-based - install from git)
if ! command_exists "ghauri" && [ "$USE_VENV" = true ]; then
    echo -e "${YELLOW}[*] Installing ghauri (advanced SQLi scanner)...${NC}"
    # Ghauri is not on PyPI, must install from git
    $PIP_CMD install git+https://github.com/r0oth3x49/ghauri.git >/dev/null 2>&1
    if [ -f "$BACKEND_VENV/bin/ghauri" ]; then
        echo -e "${GREEN}[✓] ghauri${NC} - installed successfully (in venv)"
    else
        echo -e "${YELLOW}[!] ghauri${NC} - installation failed (optional - advanced SQLi)"
    fi
elif ! command_exists "ghauri"; then
    echo -e "${YELLOW}[*] Installing ghauri (advanced SQLi scanner)...${NC}"
    $PIP_CMD install git+https://github.com/r0oth3x49/ghauri.git >/dev/null 2>&1
    if command_exists "ghauri"; then
        echo -e "${GREEN}[✓] ghauri${NC} - installed successfully"
    else
        echo -e "${YELLOW}[!] ghauri${NC} - installation failed (optional - advanced SQLi)"
    fi
fi

# Dirsearch - Directory Scanner (Python-based)
if ! command_exists "dirsearch" && [ "$USE_VENV" = true ]; then
    echo -e "${YELLOW}[*] Installing dirsearch (directory scanner)...${NC}"
    $PIP_CMD install dirsearch >/dev/null 2>&1
    if [ -f "$BACKEND_VENV/bin/dirsearch" ]; then
        echo -e "${GREEN}[✓] dirsearch${NC} - installed successfully (in venv)"
    else
        echo -e "${YELLOW}[!] dirsearch${NC} - installation failed (use gobuster instead)"
    fi
elif ! command_exists "dirsearch"; then
    echo -e "${YELLOW}[*] Installing dirsearch (directory scanner)...${NC}"
    $PIP_CMD install dirsearch >/dev/null 2>&1 || {
        git clone --depth 1 https://github.com/maurosoria/dirsearch.git /tmp/dirsearch 2>/dev/null
        if [ -d "/tmp/dirsearch" ]; then
            sudo cp /tmp/dirsearch/dirsearch.py /usr/local/bin/dirsearch
            sudo chmod +x /usr/local/bin/dirsearch
            rm -rf /tmp/dirsearch
        fi
    }
    if command_exists "dirsearch"; then
        echo -e "${GREEN}[✓] dirsearch${NC} - installed successfully"
    else
        echo -e "${YELLOW}[!] dirsearch${NC} - installation failed (use gobuster instead)"
    fi
fi

echo ""
echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║              INSTALLING PYTHON DEPENDENCIES                       ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${YELLOW}[*] Installing Python packages...${NC}"
$PIP_CMD install --upgrade requests beautifulsoup4 urllib3 colorama 2>/dev/null && {
    echo -e "${GREEN}[✓] Python packages installed${NC}"
} || {
    echo -e "${YELLOW}[!] Some Python packages may not have installed${NC}"
}

echo ""
echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║              DOWNLOADING WORDLISTS (Optional)                     ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Create wordlists directory
WORDLIST_DIR="$HOME/.owasp_auditor/wordlists"
mkdir -p "$WORDLIST_DIR"

# Download SecLists if not exists (optional, can be large)
if [ ! -d "$WORDLIST_DIR/SecLists" ]; then
    echo -e "${YELLOW}[*] SecLists wordlists not found${NC}"
    echo -e "${CYAN}[?] Do you want to download SecLists (~500MB)? [y/N]${NC}"
    read -t 10 -n 1 -r DOWNLOAD_SECLISTS || DOWNLOAD_SECLISTS="n"
    echo ""

    if [[ $DOWNLOAD_SECLISTS =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}[*] Downloading SecLists wordlists (this may take a few minutes)...${NC}"
        git clone --depth 1 https://github.com/danielmiessler/SecLists.git "$WORDLIST_DIR/SecLists" 2>/dev/null && {
            echo -e "${GREEN}[✓] SecLists downloaded to $WORDLIST_DIR/SecLists${NC}"
        } || {
            echo -e "${RED}[✗] SecLists download failed${NC}"
        }
    else
        echo -e "${YELLOW}[!] Skipping SecLists download${NC}"
        echo -e "${CYAN}    You can download later with: git clone https://github.com/danielmiessler/SecLists.git $WORDLIST_DIR/SecLists${NC}"
    fi
else
    echo -e "${GREEN}[✓] SecLists already exists at $WORDLIST_DIR/SecLists${NC}"
fi

echo ""
echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║                  INSTALLATION SUMMARY                             ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check installed tools (dirb only for Linux)
if [ "$OS" = "macos" ]; then
    TOOLS=("nmap" "nikto" "sqlmap" "gobuster" "wpscan" "whatweb" "wafw00f" "wapiti" "commix" "ffuf" "subfinder" "httpx" "nuclei" "testssl.sh" "sslyze" "dalfox" "katana" "naabu" "arjun" "ghauri" "dirsearch")
else
    TOOLS=("nmap" "nikto" "sqlmap" "dirb" "gobuster" "wpscan" "whatweb" "wafw00f" "wapiti" "commix" "ffuf" "subfinder" "httpx" "nuclei" "testssl.sh" "sslyze" "dalfox" "katana" "naabu" "arjun" "ghauri" "dirsearch")
fi

INSTALLED=0
TOTAL=${#TOOLS[@]}

echo -e "${BOLD}Installed Tools:${NC}"
echo ""

for tool in "${TOOLS[@]}"; do
    if command_exists "$tool"; then
        # Get version or path
        tool_path=$(command -v "$tool")
        echo -e "  ${GREEN}✓${NC} ${BOLD}$tool${NC} - $tool_path"
        ((INSTALLED++))
    else
        echo -e "  ${RED}✗${NC} ${BOLD}$tool${NC} - not installed"
    fi
done

echo ""
echo -e "${CYAN}═══════════════════════════════════════════════════════════════════${NC}"
PERCENTAGE=$((INSTALLED * 100 / TOTAL))
echo -e "${BOLD}Status: $INSTALLED/$TOTAL tools installed ($PERCENTAGE%)${NC}"
echo -e "${CYAN}═══════════════════════════════════════════════════════════════════${NC}"
echo ""

if [ $INSTALLED -eq $TOTAL ]; then
    echo -e "${GREEN}${BOLD}╔═══════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}${BOLD}║              ✓ ALL TOOLS INSTALLED SUCCESSFULLY! ✓                ║${NC}"
    echo -e "${GREEN}${BOLD}╚═══════════════════════════════════════════════════════════════════╝${NC}"
elif [ $INSTALLED -ge 10 ]; then
    echo -e "${GREEN}${BOLD}╔═══════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}${BOLD}║           ✓ INSTALLATION COMPLETE - READY TO USE! ✓              ║${NC}"
    echo -e "${GREEN}${BOLD}╚═══════════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo -e "${YELLOW}[!] Some optional tools are missing, but the auditor is fully functional${NC}"
else
    echo -e "${YELLOW}${BOLD}╔═══════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${YELLOW}${BOLD}║   INSTALLATION COMPLETE (some required tools are missing)         ║${NC}"
    echo -e "${YELLOW}${BOLD}╚═══════════════════════════════════════════════════════════════════╝${NC}"
fi

echo ""
echo -e "${CYAN}${BOLD}🚀 Quick Start:${NC}"
echo ""
echo -e "  ${GREEN}1.${NC} Configure environment:  ${BOLD}cp .env.example .env${NC}"
echo -e "  ${GREEN}2.${NC} Install Python deps:    ${BOLD}cd backend && pip install -r requirements.txt${NC}"
echo -e "  ${GREEN}3.${NC} Install Playwright:     ${BOLD}cd backend && playwright install chromium${NC}"
echo -e "  ${GREEN}4.${NC} Start services:         ${BOLD}./scripts/run_services.sh${NC}"
echo -e "  ${GREEN}5.${NC} Check documentation:    ${BOLD}cat README.md${NC}"
echo ""

if [ "$PKG_MGR" = "brew" ]; then
    echo -e "${YELLOW}${BOLD}macOS Notes:${NC}"
    echo -e "  • dirb not available - use ${BOLD}gobuster${NC} instead"
    echo -e "  • Add Homebrew to PATH: ${CYAN}export PATH=\"/opt/homebrew/bin:\$PATH\"${NC}"
    echo ""
elif [ "$PKG_MGR" = "dnf" ]; then
    echo -e "${YELLOW}${BOLD}Rocky Linux/RHEL Notes:${NC}"
    echo -e "  • Some tools may require EPEL repository (already enabled)"
    echo -e "  • Go-based tools are installed as precompiled binaries from GitHub"
    echo ""
fi

echo -e "${CYAN}═══════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}${BOLD}Installation completed on: $OS_NAME${NC}"
echo -e "${CYAN}═══════════════════════════════════════════════════════════════════${NC}"
echo ""
