# Installation Script for Attack Testing Tools
# Run this script as Administrator

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AI Sandbox - Tool Installation Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if running as Administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-Host "ERROR: This script must be run as Administrator!" -ForegroundColor Red
    Write-Host "Right-click PowerShell and select 'Run as Administrator'" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Press any key to exit..."
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    exit 1
}

Write-Host "✓ Running as Administrator" -ForegroundColor Green
Write-Host ""

# Check Chocolatey
Write-Host "Checking Chocolatey..." -ForegroundColor Yellow
try {
    $chocoVersion = choco --version
    Write-Host "✓ Chocolatey is installed (v$chocoVersion)" -ForegroundColor Green
} catch {
    Write-Host "✗ Chocolatey not found. Installing..." -ForegroundColor Red
    Set-ExecutionPolicy Bypass -Scope Process -Force
    [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
    iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
    Write-Host "✓ Chocolatey installed" -ForegroundColor Green
}
Write-Host ""

# Install nmap
Write-Host "Installing nmap..." -ForegroundColor Yellow
try {
    $nmapCheck = Get-Command nmap -ErrorAction SilentlyContinue
    if ($nmapCheck) {
        Write-Host "✓ nmap is already installed" -ForegroundColor Green
        nmap --version
    } else {
        choco install nmap -y
        Write-Host "✓ nmap installed successfully" -ForegroundColor Green
    }
} catch {
    Write-Host "✗ Failed to install nmap" -ForegroundColor Red
    Write-Host "You can manually install from: https://nmap.org/download.html" -ForegroundColor Yellow
}
Write-Host ""

# Check for Burp Suite
Write-Host "Checking for Burp Suite..." -ForegroundColor Yellow
$burpPaths = @(
    "C:\Program Files\BurpSuiteCommunity\BurpSuiteCommunity.exe",
    "C:\Program Files (x86)\BurpSuiteCommunity\BurpSuiteCommunity.exe",
    "$env:LOCALAPPDATA\Programs\BurpSuiteCommunity\BurpSuiteCommunity.exe"
)

$burpFound = $false
foreach ($path in $burpPaths) {
    if (Test-Path $path) {
        Write-Host "✓ Burp Suite found at: $path" -ForegroundColor Green
        $burpFound = $true
        break
    }
}

if (-not $burpFound) {
    Write-Host "✗ Burp Suite not found" -ForegroundColor Red
    Write-Host "Please download and install from:" -ForegroundColor Yellow
    Write-Host "  https://portswigger.net/burp/communitydownload" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "After installation, run this script again to verify." -ForegroundColor Yellow
}
Write-Host ""

# Check AWS CLI
Write-Host "Checking AWS CLI..." -ForegroundColor Yellow
try {
    $awsVersion = aws --version
    Write-Host "✓ AWS CLI is installed" -ForegroundColor Green
    Write-Host "  $awsVersion" -ForegroundColor Gray
} catch {
    Write-Host "✗ AWS CLI not found" -ForegroundColor Red
    Write-Host "Install from: https://aws.amazon.com/cli/" -ForegroundColor Yellow
}
Write-Host ""

# Check kubectl
Write-Host "Checking kubectl..." -ForegroundColor Yellow
try {
    $kubectlVersion = kubectl version --client --short
    Write-Host "✓ kubectl is installed" -ForegroundColor Green
    Write-Host "  $kubectlVersion" -ForegroundColor Gray
} catch {
    Write-Host "⚠ kubectl not found (optional, only needed for Kubernetes management)" -ForegroundColor Yellow
    Write-Host "Install with: choco install kubernetes-cli -y" -ForegroundColor Cyan
}
Write-Host ""

# Check curl
Write-Host "Checking curl..." -ForegroundColor Yellow
try {
    $curlVersion = curl --version
    Write-Host "✓ curl is available" -ForegroundColor Green
} catch {
    Write-Host "⚠ curl not found (Windows 10+ should have it built-in)" -ForegroundColor Yellow
}
Write-Host ""

# Summary
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Installation Summary" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Verification tests
Write-Host "Running verification tests..." -ForegroundColor Yellow
Write-Host ""

$allGood = $true

# Test nmap
try {
    $nmapTest = nmap --version 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ nmap: Working" -ForegroundColor Green
    } else {
        Write-Host "✗ nmap: Not working properly" -ForegroundColor Red
        $allGood = $false
    }
} catch {
    Write-Host "✗ nmap: Not installed or not in PATH" -ForegroundColor Red
    $allGood = $false
}

# Test AWS CLI
try {
    $awsTest = aws --version 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ AWS CLI: Working" -ForegroundColor Green
    } else {
        Write-Host "✗ AWS CLI: Not working properly" -ForegroundColor Red
        $allGood = $false
    }
} catch {
    Write-Host "✗ AWS CLI: Not installed" -ForegroundColor Red
    $allGood = $false
}

Write-Host ""

if ($allGood) {
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "✓ Core tools are ready!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Yellow
    Write-Host "1. Install Burp Suite (if not already installed)" -ForegroundColor White
    Write-Host "2. Configure browser proxy for Burp Suite" -ForegroundColor White
    Write-Host "3. Install Burp CA certificate in browser" -ForegroundColor White
    Write-Host "4. Review PREPARATION_CHECKLIST.md for detailed setup" -ForegroundColor White
    Write-Host ""
} else {
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "⚠ Some tools need attention" -ForegroundColor Yellow
    Write-Host "========================================" -ForegroundColor Red
    Write-Host ""
}

Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

