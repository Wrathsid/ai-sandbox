# Quick Installation Guide - Attack Testing Tools

## 🚀 Quick Start (Run as Administrator)

### Step 1: Open PowerShell as Administrator

1. Press `Windows Key + X`
2. Select **"Windows PowerShell (Admin)"** or **"Terminal (Admin)"**
3. Navigate to your project:
   ```powershell
   cd "C:\Users\Siddharth\OneDrive\Desktop\Cloud_demo_1"
   ```

### Step 2: Run Installation Script

```powershell
.\install-tools.ps1
```

This will automatically install:
- ✅ nmap (network scanning)
- ✅ Check for Burp Suite
- ✅ Verify AWS CLI
- ✅ Check kubectl

---

## 📦 Manual Installation (If Script Fails)

### Install nmap

**Option 1: Using Chocolatey (Recommended)**
```powershell
# Run PowerShell as Administrator
choco install nmap -y
```

**Option 2: Manual Download**
1. Visit: https://nmap.org/download.html
2. Download Windows installer
3. Run installer
4. Add to PATH if needed

**Verify:**
```powershell
nmap --version
```

### Install Burp Suite Community Edition

1. **Download:**
   - Visit: https://portswigger.net/burp/communitydownload
   - Download Windows installer

2. **Install:**
   - Run the installer
   - Follow installation wizard
   - Install to default location

3. **Launch:**
   - Open Burp Suite
   - Click through setup wizard
   - Choose "Temporary project"
   - Click "Start Burp"

4. **Verify:**
   - Burp Suite should open and show dashboard
   - Go to **Proxy → Intercept** tab

---

## 🔧 Browser Configuration for Burp Suite

### Chrome/Edge Setup

**Method 1: System Proxy (Easiest)**
1. Windows Settings → Network & Internet → Proxy
2. Manual proxy setup:
   - **Address:** `127.0.0.1`
   - **Port:** `8080`
   - Turn ON "Use proxy server"

**Method 2: Extension (Recommended)**
1. Install "Proxy SwitchyOmega" extension
2. Configure:
   - Proxy Server: `127.0.0.1`
   - Port: `8080`
   - Protocol: HTTP

### Firefox Setup

1. Settings → Network Settings
2. Manual proxy configuration:
   - **HTTP Proxy:** `127.0.0.1`
   - **Port:** `8080`
   - Check "Use this proxy server for all protocols"

---

## 🔐 Install Burp CA Certificate

**Why:** To intercept HTTPS traffic without certificate errors

### Step 1: Export Certificate from Burp

1. Open Burp Suite
2. Go to: **Proxy → Options → Proxy Listeners**
3. Click **Import / Export CA Certificate**
4. Select **Certificate in DER format**
5. Click **Export**
6. Save as: `burp-cert.der` (remember location)

### Step 2: Install in Chrome/Edge

1. Open Chrome/Edge
2. Settings → Privacy and Security → Security
3. Click **Manage certificates**
4. Go to **Authorities** tab
5. Click **Import**
6. Select `burp-cert.der`
7. Check **"Trust this CA to identify websites"**
8. Click **OK**

### Step 3: Install in Firefox

1. Open Firefox
2. Settings → Privacy & Security
3. Scroll to **Certificates** section
4. Click **View Certificates**
5. Go to **Authorities** tab
6. Click **Import**
7. Select `burp-cert.der`
8. Check **"Trust this CA to identify websites"**
9. Click **OK**

### Step 4: Verify

1. Enable Burp proxy (Intercept is ON)
2. Configure browser to use proxy
3. Visit: https://www.google.com
4. Should work without certificate errors

---

## ✅ Verification Checklist

After installation, verify everything works:

- [ ] **nmap installed:**
  ```powershell
  nmap --version
  nmap google.com
  ```

- [ ] **Burp Suite installed and running:**
  - Open Burp Suite
  - Dashboard should appear

- [ ] **Browser proxy configured:**
  - Proxy set to `127.0.0.1:8080`
  - Can browse websites

- [ ] **Burp CA certificate installed:**
  - Can visit HTTPS sites without errors
  - Certificate shows as trusted

- [ ] **Burp interception working:**
  - Enable intercept in Burp
  - Visit any website
  - Request appears in Burp Intercept tab

- [ ] **AWS CLI configured:**
  ```powershell
  aws --version
  aws configure list
  ```

---

## 🧪 Test Your Setup

### Test 1: nmap Scanning
```powershell
# Scan a test website
nmap -sV google.com

# Should show open ports and services
```

### Test 2: Burp Suite Interception
1. Open Burp Suite
2. **Proxy → Intercept** → Click **Intercept is on**
3. Configure browser proxy
4. Visit: `http://example.com`
5. Request should appear in Burp Suite

### Test 3: HTTPS Interception
1. With Burp proxy enabled
2. Visit: `https://www.google.com`
3. Should work without certificate warnings
4. Request/response visible in Burp Suite

---

## 📋 Complete Preparation Checklist

Before starting your services:

- [ ] nmap installed and working
- [ ] Burp Suite installed and launched
- [ ] Browser proxy configured
- [ ] Burp CA certificate installed
- [ ] Interception tested and working
- [ ] AWS CLI configured
- [ ] kubectl installed (optional)
- [ ] All tools verified

---

## 🚀 Next Steps

Once all tools are installed:

1. **Review:** `PREPARATION_CHECKLIST.md` for detailed checklist
2. **Start Services:** Follow `MANUAL_SHUTDOWN_STARTUP.md`
3. **Begin Testing:** Follow `NETWORK_SCANNING_AND_BURP_GUIDE.md`

---

## ❓ Troubleshooting

### nmap not found
- Restart PowerShell after installation
- Check PATH: `$env:PATH`
- Reinstall nmap

### Burp Suite not intercepting
- Check proxy is enabled in browser
- Verify Burp proxy listener is running (Port 8080)
- Check firewall isn't blocking

### Certificate errors in browser
- Re-export certificate from Burp
- Re-install certificate in browser
- Clear browser cache

### Can't connect to proxy
- Check Burp Suite is running
- Verify proxy port is 8080
- Check Windows Firewall settings

---

## 📚 Related Documents

- **PREPARATION_CHECKLIST.md** - Detailed preparation steps
- **NETWORK_SCANNING_AND_BURP_GUIDE.md** - How to use the tools
- **MANUAL_SHUTDOWN_STARTUP.md** - How to start services

---

**Status:** ⏳ Installation Phase  
**Goal:** All tools installed and verified before starting services

