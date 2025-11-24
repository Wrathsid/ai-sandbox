# Pre-Attack Preparation Checklist

> **Before starting your services and conducting attacks, ensure all tools are installed and configured.**

## ✅ Tool Installation Checklist

### 1. Network Scanning Tools

- [ ] **nmap** - Network scanning and service discovery
- [ ] **curl** - HTTP client for testing endpoints
- [ ] **wget** (optional) - Alternative HTTP client

### 2. Web Application Security Testing

- [ ] **Burp Suite Community Edition** - Web proxy and security testing
- [ ] **Browser** (Chrome/Firefox) - Configured with Burp proxy
- [ ] **Burp CA Certificate** - Installed in browser

### 3. AWS Tools

- [ ] **AWS CLI** - Already installed ✓
- [ ] **kubectl** - Kubernetes command-line tool
- [ ] **AWS credentials configured** - For accessing infrastructure

### 4. Optional but Helpful

- [ ] **Postman** - API testing (alternative to Burp)
- [ ] **Wireshark** - Packet analysis (advanced)
- [ ] **Git** - Already installed ✓

---

## 📋 Installation Steps

### Step 1: Install nmap

**Option A: Using Chocolatey (Recommended)**
```powershell
# Check if Chocolatey is installed
choco --version

# If not installed, install Chocolatey first:
# Run PowerShell as Administrator, then:
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# Install nmap
choco install nmap -y
```

**Option B: Manual Installation**
1. Download from: https://nmap.org/download.html
2. Run installer
3. Add to PATH if not automatic

**Verify Installation:**
```powershell
nmap --version
```

### Step 2: Install Burp Suite Community Edition

1. **Download Burp Suite:**
   - Visit: https://portswigger.net/burp/communitydownload
   - Download the Windows installer
   - Run the installer

2. **Launch Burp Suite:**
   - Open Burp Suite
   - Click through setup wizard
   - Choose "Temporary project" or create new project
   - Click "Start Burp"

3. **Verify Installation:**
   - Burp Suite should open and show the dashboard

### Step 3: Configure Browser for Burp Suite

**For Chrome/Edge:**
1. Install extension: "Proxy SwitchyOmega" (optional but helpful)
2. Or use system proxy settings:
   - Settings → System → Proxy
   - Manual proxy: `127.0.0.1:8080`

**For Firefox:**
1. Settings → Network Settings
2. Manual proxy configuration
3. HTTP Proxy: `127.0.0.1` Port: `8080`
4. Check "Use this proxy server for all protocols"

### Step 4: Install Burp CA Certificate

**Export Certificate from Burp:**
1. In Burp Suite: **Proxy → Options → Proxy Listeners**
2. Click **Import / Export CA Certificate**
3. Export in **Certificate in DER format**
4. Save as `burp-cert.der` (remember the location)

**Install in Chrome/Edge:**
1. Settings → Privacy and Security → Security
2. Manage certificates → Authorities tab
3. Import → Select `burp-cert.der`
4. Check "Trust this CA to identify websites"

**Install in Firefox:**
1. Settings → Privacy & Security → Certificates
2. View Certificates → Authorities → Import
3. Select `burp-cert.der`
4. Check "Trust this CA to identify websites"

### Step 5: Verify kubectl (if needed)

```powershell
kubectl version --client
```

If not installed:
```powershell
# Install via Chocolatey
choco install kubernetes-cli -y

# Or download from: https://kubernetes.io/docs/tasks/tools/install-kubectl-windows/
```

### Step 6: Verify AWS CLI

```powershell
aws --version
aws configure list
```

---

## 🧪 Verification Tests

### Test 1: nmap Works
```powershell
nmap --version
nmap google.com
```

### Test 2: Burp Suite Proxy Works
1. Open Burp Suite
2. Go to **Proxy → Intercept** tab
3. Click **Intercept is on**
4. Configure browser to use proxy (127.0.0.1:8080)
5. Visit any website
6. Request should appear in Burp Suite Intercept tab

### Test 3: Browser Can Access HTTPS
1. With Burp proxy enabled
2. Visit: https://www.google.com
3. Should work without certificate errors (if CA cert installed correctly)

---

## 📝 Pre-Attack Preparation

Before starting services, ensure:

- [ ] All tools installed and verified
- [ ] Burp Suite configured and tested
- [ ] Browser proxy working
- [ ] CA certificate installed
- [ ] nmap can scan networks
- [ ] AWS CLI configured with credentials
- [ ] kubectl installed (if using Kubernetes)

---

## 🚀 Ready to Start?

Once all tools are installed and verified:

1. **Start your services** (follow `MANUAL_SHUTDOWN_STARTUP.md`)
2. **Wait for services to be ready** (~20-30 minutes)
3. **Begin network scanning** (follow `NETWORK_SCANNING_AND_BURP_GUIDE.md`)
4. **Start capturing packets** in Burp Suite

---

## 📚 Related Documents

- **NETWORK_SCANNING_AND_BURP_GUIDE.md** - How to use these tools
- **MANUAL_SHUTDOWN_STARTUP.md** - How to start services
- **ATTACK_PROMPTS.md** - Attack prompts to use

---

**Status:** ⏳ Preparation Phase  
**Next Step:** Install tools → Start services → Begin testing

