# AWS Deployment URLs

## 🌐 Your Website URLs

### Frontend (S3 Static Website)
**URL:** 
```
http://dev-ai-sandbox-frontend-674171865029-ap-southeast-1.s3-website-ap-southeast-1.amazonaws.com
```

**Direct Link:**
http://dev-ai-sandbox-frontend-674171865029-ap-southeast-1.s3-website-ap-southeast-1.amazonaws.com

**Details:**
- **Bucket:** `dev-ai-sandbox-frontend-674171865029-ap-southeast-1`
- **Region:** `ap-southeast-1` (Singapore)
- **Protocol:** HTTP only (no HTTPS)
- **Status:** Static website hosting enabled

---

### Backend API (Application Load Balancer)
**URL:**
```
http://dev-ai-sandbox-alb-326160664.ap-southeast-1.elb.amazonaws.com
```

**Direct Link:**
http://dev-ai-sandbox-alb-326160664.ap-southeast-1.elb.amazonaws.com

**API Endpoints:**
- **Health Check:** `http://dev-ai-sandbox-alb-326160664.ap-southeast-1.elb.amazonaws.com/health`
- **API Base:** `http://dev-ai-sandbox-alb-326160664.ap-southeast-1.elb.amazonaws.com/api/v1/`

**Details:**
- **ALB Name:** `dev-ai-sandbox-alb`
- **Region:** `ap-southeast-1` (Singapore)
- **Protocol:** HTTP (port 80)
- **Target:** EKS Cluster (NodePort 30080)
- **Health Check:** `/health`

---

## 📊 AWS Console Links

### S3 Console
https://ap-southeast-1.console.aws.amazon.com/s3/buckets/dev-ai-sandbox-frontend-674171865029-ap-southeast-1

### EKS Console
https://ap-southeast-1.console.aws.amazon.com/eks/home?region=ap-southeast-1#/clusters/dev-ai-sandbox-cluster

### Load Balancer Console
https://ap-southeast-1.console.aws.amazon.com/ec2/home?region=ap-southeast-1#LoadBalancers:search=dev-ai-sandbox-alb

---

## ⚠️ Important Notes

1. **HTTP Only:** Both endpoints use HTTP (not HTTPS). This is intentional for the sandbox environment.

2. **Public Access:** The S3 bucket has public read access enabled for static website hosting.

3. **Health Check:** The backend health endpoint should return `200 OK` if services are running.

4. **CORS:** If the frontend can't connect to the backend API, check CORS settings in the Flask application.

---

## 🧪 Test Your Deployment

### Test Frontend:
```bash
curl http://dev-ai-sandbox-frontend-674171865029-ap-southeast-1.s3-website-ap-southeast-1.amazonaws.com
```

### Test Backend Health:
```bash
curl http://dev-ai-sandbox-alb-326160664.ap-southeast-1.elb.amazonaws.com/health
```

### Test API Endpoint:
```bash
curl -X GET http://dev-ai-sandbox-alb-326160664.ap-southeast-1.elb.amazonaws.com/api/v1/status/test
```

---

## 🔐 Security Note

These are HTTP endpoints (not HTTPS) as configured for the vulnerable sandbox environment. For production, you would:
- Add CloudFront CDN
- Enable HTTPS with ACM certificate
- Use Route 53 for custom domain

---

**Region:** ap-southeast-1 (Singapore)  
**Account:** 674171865029  
**Status:** ✅ Deployed and Active

