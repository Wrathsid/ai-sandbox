"""
Security Posture Scoring Engine
Calculates comprehensive security scores from vulnerability findings
"""

import logging
from typing import List, Dict
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class SecurityPosture:
    """Calculate and manage security posture scores"""
    
    # Severity weighting for score calculation
    SEVERITY_WEIGHTS = {
        'CRITICAL': 20,
        'HIGH': 10,
        'MEDIUM': 5,
        'LOW': 2,
        'INFO': 0
    }
    
    # Category weights (must sum to 1.0)
    CATEGORY_WEIGHTS = {
        'network': 0.25,
        'application': 0.35,
        'infrastructure': 0.25,
        'data_protection': 0.15
    }
    
    # Vulnerability type to category mapping
    CATEGORY_MAPPING = {
        # Network Security
        'Missing Security Header': 'network',
        'CORS Misconfiguration': 'network',
        'Information Disclosure': 'network',
        'SSL/TLS Issue': 'network',
        'Open Port': 'network',
        'Insecure Protocol': 'network',
        
        # Application Security
        'SQL Injection': 'application',
        'XSS': 'application',
        'CSRF': 'application',
        'Broken Access Control': 'application',
        'SSRF': 'application',
        'Authentication Bypass': 'application',
        'API Security': 'application',
        'Insecure Deserialization': 'application',
        'Business Logic Flaw': 'application',
        
        # Infrastructure Security
        'AWS Misconfiguration': 'infrastructure',
        'S3 Bucket': 'infrastructure',
        'CloudFront Issue': 'infrastructure',
        'Certificate Issue': 'infrastructure',
        'Subdomain Exposure': 'infrastructure',
        
        # Data Protection
        'Data Exposure': 'data_protection',
        'Sensitive Data': 'data_protection',
        'Encryption Issue': 'data_protection',
        'Security Logging': 'data_protection',
        'Log Injection': 'data_protection'
    }
    
    @staticmethod
    def calculate_security_score(findings: List[Dict]) -> Dict:
        """
        Calculate comprehensive security score from findings
        
        Args:
            findings: List of vulnerability findings
        
        Returns:
            Dict with overall score, category breakdown, and grade
        """
        if not findings:
            return {
                'overall': 100,
                'grade': 'A+',
                'categories': {
                    'network': 100,
                    'application': 100,
                    'infrastructure': 100,
                    'data_protection': 100
                },
                'summary': 'No vulnerabilities detected',
                'findings_count': 0,
                'critical_count': 0,
                'calculated_at': datetime.now(timezone.utc).isoformat()
            }
        
        # Calculate category scores
        category_scores = SecurityPosture._calculate_category_scores(findings)
        
        # Calculate weighted overall score
        overall_score = SecurityPosture._calculate_overall_score(category_scores)
        
        # Get grade
        grade = SecurityPosture._get_grade(overall_score)
        
        # Count findings by severity
        severity_counts = SecurityPosture._count_by_severity(findings)
        
        # Generate summary
        summary = SecurityPosture._generate_summary(overall_score, severity_counts, category_scores)
        
        return {
            'overall': round(overall_score, 1),
            'grade': grade,
            'categories': {k: round(v, 1) for k, v in category_scores.items()},
            'summary': summary,
            'findings_count': len(findings),
            'critical_count': severity_counts.get('CRITICAL', 0),
            'severity_breakdown': severity_counts,
            'calculated_at': datetime.now(timezone.utc).isoformat()
        }
    
    @staticmethod
    def _calculate_category_scores(findings: List[Dict]) -> Dict[str, float]:
        """Calculate score for each category"""
        # Initialize category deductions
        category_deductions: Dict[str, float] = {
            'network': 0.0,
            'application': 0.0,
            'infrastructure': 0.0,
            'data_protection': 0.0
        }
        
        # Count findings per category for diminishing returns
        category_counts = {k: 0 for k in category_deductions.keys()}
        
        # Process each finding
        for finding in findings:
            vuln_type = finding.get('vuln_type', '')
            severity = finding.get('severity', 'INFO')
            
            # Determine category
            category = SecurityPosture._get_category(vuln_type)
            
            # Get base deduction for severity
            base_deduction = SecurityPosture.SEVERITY_WEIGHTS.get(severity, 0)
            
            # Apply diminishing returns (each additional finding in same category has less impact)
            diminishing_factor = 1.0 / (1 + category_counts[category] * 0.15)
            actual_deduction = base_deduction * diminishing_factor
            
            category_deductions[category] += actual_deduction
            category_counts[category] += 1
        
        # Calculate final scores (100 - deductions, minimum 0)
        category_scores = {}
        for category, deduction in category_deductions.items():
            score = max(0, 100 - deduction)
            category_scores[category] = score
        
        return category_scores
    
    @staticmethod
    def _get_category(vuln_type: str) -> str:
        """Map vulnerability type to category"""
        # Check for exact match
        for key, category in SecurityPosture.CATEGORY_MAPPING.items():
            if key.lower() in vuln_type.lower():
                return category
        
        # Default to application if unknown
        return 'application'
    
    @staticmethod
    def _calculate_overall_score(category_scores: Dict[str, float]) -> float:
        """Calculate weighted overall score"""
        overall = 0.0
        for category, score in category_scores.items():
            weight = SecurityPosture.CATEGORY_WEIGHTS.get(category, 0)
            overall += score * weight
        return overall
    
    @staticmethod
    def _get_grade(score: float) -> str:
        """Convert score to letter grade"""
        if score >= 97:
            return 'A+'
        elif score >= 93:
            return 'A'
        elif score >= 90:
            return 'A-'
        elif score >= 87:
            return 'B+'
        elif score >= 83:
            return 'B'
        elif score >= 80:
            return 'B-'
        elif score >= 77:
            return 'C+'
        elif score >= 73:
            return 'C'
        elif score >= 70:
            return 'C-'
        elif score >= 67:
            return 'D+'
        elif score >= 63:
            return 'D'
        elif score >= 60:
            return 'D-'
        else:
            return 'F'
    
    @staticmethod
    def _count_by_severity(findings: List[Dict]) -> Dict[str, int]:
        """Count findings by severity level"""
        counts = {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0, 'INFO': 0}
        for finding in findings:
            severity = finding.get('severity', 'INFO')
            counts[severity] = counts.get(severity, 0) + 1
        return counts
    
    @staticmethod
    def _generate_summary(score: float, severity_counts: Dict, category_scores: Dict) -> str:
        """Generate human-readable summary"""
        grade = SecurityPosture._get_grade(score)
        
        # Find weakest category
        weakest_category = min(category_scores, key=lambda k: category_scores[k])
        weakest_score = category_scores[weakest_category]
        
        # Build summary
        if score >= 90:
            summary = f"Excellent security posture (Grade {grade}). "
        elif score >= 75:
            summary = f"Good security posture (Grade {grade}). "
        elif score >= 60:
            summary = f"Fair security posture (Grade {grade}). "
        else:
            summary = f"Poor security posture (Grade {grade}). "
        
        # Add critical findings warning
        if severity_counts.get('CRITICAL', 0) > 0:
            summary += f"⚠️ {severity_counts['CRITICAL']} CRITICAL vulnerabilities require immediate attention. "
        
        # Add weakest area
        if weakest_score < 80:
            summary += f"Focus on improving {weakest_category.replace('_', ' ')} (score: {round(weakest_score, 1)})."
        
        return summary


# Convenience function for scanner integration
def calculate_security_score(findings: List[Dict]) -> Dict:
    """Calculate security posture score - convenience wrapper"""
    return SecurityPosture.calculate_security_score(findings)
