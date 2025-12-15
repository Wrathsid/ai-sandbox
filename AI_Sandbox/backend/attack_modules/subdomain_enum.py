"""
Subdomain Enumeration Module
Discovers subdomains using DNS queries and common patterns
"""

import socket
import dns.resolver
from urllib.parse import urlparse
from security_scanner import ScanResult

def enumerate_subdomains(target_url: str, session, intensity='active', **kwargs) -> list:
    """
    Enumerate subdomains of target domain
    """
    findings = []
    parsed = urlparse(target_url)
    domain = parsed.netloc.replace('www.', '').replace(':' + str(parsed.port) if parsed.port else '', '')
    
    # Common subdomain prefixes
    common_subdomains = [
        'www', 'mail', 'ftp', 'localhost', 'webmail', 'smtp', 'pop', 'ns1', 'webdisk',
        'ns2', 'cpanel', 'whm', 'autodiscover', 'autoconfig', 'admin', 'api', 'dev',
        'staging', 'test', 'demo', 'beta', 'portal', 'blog', 'shop', 'store', 'mobile',
        'app', 'dashboard', 'console', 'secure', 'vpn', 'ssh', 'git', 'gitlab', 'github',
        'jenkins', 'ci', 'cd', 'grafana', 'prometheus', 'kibana', 'elasticsearch',
        'mysql', 'postgres', 'db', 'database', 'backup', 'backups', 'logs', 'metrics',
        'monitoring', 'status', 'health', 'assets', 'static', 'cdn', 'media', 'images',
        'uploads', 'files', 'download', 'downloads', 's3', 'cloudfront'
    ]
    
    # Limit subdomains based on intensity
    if intensity == 'passive':
        subdomains_to_check = common_subdomains[:10]
    elif intensity == 'active':
        subdomains_to_check = common_subdomains[:30]
    else:  # aggressive
        subdomains_to_check = common_subdomains
    
    discovered_subdomains = []
    
    for subdomain in subdomains_to_check:
        full_domain = f"{subdomain}.{domain}"
        
        try:
            # Try DNS resolution
            answers = dns.resolver.resolve(full_domain, 'A')
            ip_addresses = [str(rdata) for rdata in answers]
            
            discovered_subdomains.append({
                'subdomain': full_domain,
                'ips': ip_addresses
            })
            
            # Check if it's accessible via HTTP/HTTPS
            accessible_protocols = []
            for protocol in ['https', 'http']:
                try:
                    url = f"{protocol}://{full_domain}"
                    response = session.get(url, timeout=5, verify=False, allow_redirects=False)
                    if response.status_code < 500:
                        accessible_protocols.append(protocol)
                except:
                    pass
            
            severity = "MEDIUM" if subdomain in ['admin', 'dev', 'staging', 'test', 'git', 'jenkins', 'db', 'mysql', 'postgres'] else "LOW"
            
            description = f"Subdomain '{full_domain}' discovered resolving to {', '.join(ip_addresses)}."
            if accessible_protocols:
                description += f" Accessible via {', '.join([p.upper() for p in accessible_protocols])}."
            
            findings.append(ScanResult(
                vuln_type="Subdomain Discovery",
                severity=severity,
                title=f"Subdomain Found: {full_domain}",
                description=description,
                affected_url=f"{'https' if 'https' in accessible_protocols else 'http'}://{full_domain}" if accessible_protocols else f"dns://{full_domain}",
                proof_of_concept=f"nslookup {full_domain}\n{', '.join(ip_addresses)}",
                remediation="Review if this subdomain should be publicly accessible. Ensure it follows security best practices.",
                cvss_score=6.5 if severity == "MEDIUM" else 3.0
            ))
        
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.Timeout, dns.exception.DNSException):
            # Subdomain doesn't exist
            pass
        except Exception as e:
            # Other errors
            pass
    
    # Summary finding
    if discovered_subdomains:
        findings.append(ScanResult(
            vuln_type="Infrastructure Mapping",
            severity="INFO",
            title=f"Discovered {len(discovered_subdomains)} Subdomains",
            description=f"Found {len(discovered_subdomains)} subdomains for {domain}. This reveals the infrastructure scope and potential attack surface.",
            affected_url=target_url,
            proof_of_concept="\n".join([f"- {sub['subdomain']} -> {', '.join(sub['ips'])}" for sub in discovered_subdomains]),
            remediation="Ensure all discovered subdomains are intentional and properly secured. Remove or protect any development/staging environments.",
            cvss_score=0.0
        ))
    
    return findings
