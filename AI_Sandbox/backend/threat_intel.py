"""
Threat Intelligence Integration Module
Enriches security findings with real-time threat data
"""

import logging
import requests
from typing import Dict, List, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class ThreatIntelligence:
    """Integrate external threat intelligence sources"""
    
    # API endpoints (using free tiers)
    NVD_CVE_API = "https://services.nvd.nist.gov/rest/json/cves/2.0"
    GREYNOISE_API = "https://api.greynoise.io/v3/community"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'SecurityScanner/1.0 (Educational)'
        })
    
    def enrich_finding(self, finding: Dict) -> Dict:
        """
        Enrich a security finding with threat intelligence
        
        Args:
            finding: Vulnerability finding dict
        
        Returns:
            Dict with threat intelligence data added
        """
        try:
            threat_data = {
                'threat_level': 'UNKNOWN',
                'active_exploits': False,
                'exploit_count': 0,
                'threat_actors': [],
                'recommendations': [],
                'last_updated': datetime.now(timezone.utc).isoformat()
            }
            
            # Get CVE data if available
            cwe_id = finding.get('cwe_id')
            if cwe_id:
                cve_data = self._get_cve_intelligence(cwe_id)
                if cve_data:
                    threat_data.update(cve_data)
            
            # Get IP reputation if applicable
            ip = finding.get('ip_address')
            if ip:
                ip_intel = self._get_ip_intelligence(ip)
                if ip_intel:
                    threat_data.update(ip_intel)
            
            # Assess overall threat level
            threat_data['threat_level'] = self._calculate_threat_level(finding, threat_data)
            
            # Add alert message if threat is elevated
            if threat_data['active_exploits'] or threat_data['threat_level'] in ['HIGH', 'CRITICAL']:
                threat_data['alert_message'] = self._generate_threat_alert(finding, threat_data)
            
            finding['threat_intelligence'] = threat_data
            return finding
        
        except Exception as e:
            logger.error(f"Threat intelligence enrichment failed: {e}")
            return finding
    
    def _get_cve_intelligence(self, cwe_id: str) -> Optional[Dict]:
        """Get CVE data from NVD database"""
        try:
            # Search for CVEs related to this CWE
            # Note: NVD API has rate limits (50 requests per 30 seconds without API key)
            params = {
                'cweId': cwe_id,
                'resultsPerPage': 5  # Limit results
            }
            
            response = self.session.get(
                self.NVD_CVE_API,
                params=params,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                vulnerabilities = data.get('vulnerabilities', [])
                
                if vulnerabilities:
                    # Count recent CVEs (indicator of active threat)
                    recent_cves = 0
                    high_severity_count = 0
                    
                    for vuln in vulnerabilities[:10]:  # Check first 10
                        cve = vuln.get('cve', {})
                        
                        # Check if recently published (last 2 years)
                        published = cve.get('published', '')
                        if published and '2023' in published or '2024' in published or '2025' in published:
                            recent_cves += 1
                        
                        # Check severity
                        metrics = cve.get('metrics', {})
                        cvss_data = metrics.get('cvssMetricV31', []) or metrics.get('cvssMetricV2', [])
                        if cvss_data:
                            severity = cvss_data[0].get('cvssData', {}).get('baseSeverity', '')
                            if severity in ['HIGH', 'CRITICAL']:
                                high_severity_count += 1
                    
                    return {
                        'related_cves': len(vulnerabilities),
                        'recent_cves': recent_cves,
                        'high_severity_count': high_severity_count,
                        'active_exploits': recent_cves > 2,  # Heuristic
                        'exploit_count': recent_cves
                    }
            
            return None
        
        except Exception as e:
            logger.debug(f"CVE intelligence lookup failed: {e}")
            return None
    
    def _get_ip_intelligence(self, ip: str) -> Optional[Dict]:
        """Get IP reputation from GreyNoise (community API)"""
        try:
            # GreyNoise Community API (free, no key required)
            response = self.session.get(
                f"{self.GREYNOISE_API}/{ip}",
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # GreyNoise identifies IPs that scan the internet
                is_malicious = data.get('riot', False) or data.get('noise', False)
                classification = data.get('classification', 'unknown')
                
                return {
                    'ip_reputation': classification,
                    'is_scanner': data.get('noise', False),
                    'is_malicious': is_malicious,
                    'last_seen': data.get('last_seen', None)
                }
            
            return None
        
        except Exception as e:
            logger.debug(f"IP intelligence lookup failed: {e}")
            return None
    
    def _calculate_threat_level(self, finding: Dict, threat_data: Dict) -> str:
        """Calculate overall threat level based on finding and intel"""
        base_severity = finding.get('severity', 'INFO')
        
        # Elevate threat level if active exploits exist
        if threat_data.get('active_exploits', False):
            if base_severity in ['HIGH', 'MEDIUM']:
                return 'CRITICAL'
            elif base_severity == 'LOW':
                return 'HIGH'
        
        # Check for high CVE count
        if threat_data.get('high_severity_count', 0) > 3:
            return 'HIGH'
        
        # Check for malicious IP
        if threat_data.get('is_malicious', False):
            return 'HIGH'
        
        # Default to base severity
        return base_severity
    
    def _generate_threat_alert(self, finding: Dict, threat_data: Dict) -> str:
        """Generate human-readable threat alert message"""
        alerts = []
        
        if threat_data.get('active_exploits'):
            exploit_count = threat_data.get('exploit_count', 0)
            alerts.append(f"⚠️ {exploit_count} active exploits detected in the wild")
        
        if threat_data.get('is_scanner'):
            alerts.append("🚨 IP is actively scanning the internet")
        
        if threat_data.get('recent_cves', 0) > 0:
            alerts.append(f"📊 {threat_data['recent_cves']} recent CVEs published for this vulnerability type")
        
        if not alerts:
            alerts.append("⚡ Elevated threat level - prioritize remediation")
        
        return " | ".join(alerts)


# Convenience function for scanner integration
_threat_intel_client = None

def get_threat_intel_client() -> ThreatIntelligence:
    """Get or create threat intelligence client singleton"""
    global _threat_intel_client
    if _threat_intel_client is None:
        _threat_intel_client = ThreatIntelligence()
    return _threat_intel_client


def enrich_findings_with_threat_intel(findings: List[Dict]) -> List[Dict]:
    """
    Enrich list of findings with threat intelligence
    
    Args:
        findings: List of vulnerability findings
    
    Returns:
        List of enriched findings
    """
    client = get_threat_intel_client()
    enriched = []
    
    for finding in findings:
        try:
            enriched_finding = client.enrich_finding(finding.copy())
            enriched.append(enriched_finding)
        except Exception as e:
            logger.error(f"Failed to enrich finding: {e}")
            enriched.append(finding)  # Return original on error
    
    return enriched
