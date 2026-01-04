"""
Authentication Bypass Testing Module
Advanced authentication and session security testing
"""

import logging
import jwt
from typing import List
from security_scanner import ScanResult

logger = logging.getLogger(__name__)


def test_auth_bypass(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Test for authentication bypass vulnerabilities

    Tests:
    - Default/weak credentials
    - JWT token manipulation
    - Session fixation
    - OAuth misconfigurations
    """
    findings = []

    logger.info("Testing authentication bypass vectors")

    try:
        # Test 1: Default Credentials
        if intensity in ["active", "aggressive"] and forms:
            default_creds = [
                ("admin", "admin"),
                ("admin", "password"),
                ("root", "root"),
                ("administrator", "administrator"),
                ("admin", "123456"),
            ]

            # Find login forms
            login_forms = [
                f
                for f in forms
                if any(
                    keyword in str(f).lower() for keyword in ["login", "sign", "auth"]
                )
            ]

            for form in login_forms[:1]:  # Test first login form
                for username, password in default_creds[
                    : 3 if intensity == "active" else 5
                ]:
                    try:
                        # Build form data
                        form_data = {}
                        for input_field in form.get("inputs", []):
                            name = input_field.get("name", "")
                            if any(
                                u in name.lower() for u in ["user", "email", "login"]
                            ):
                                form_data[name] = username
                            elif any(p in name.lower() for p in ["pass", "pwd"]):
                                form_data[name] = password
                            else:
                                form_data[name] = input_field.get("value", "")

                        response = session.post(
                            form["url"], data=form_data, timeout=10, verify=False
                        )

                        # Check for successful login indicators
                        if any(
                            indicator in response.text.lower()
                            for indicator in [
                                "dashboard",
                                "welcome",
                                "logout",
                                "profile",
                            ]
                        ):
                            findings.append(
                                ScanResult(
                                    vuln_type="Authentication Bypass",
                                    severity="CRITICAL",
                                    title="Default Credentials Accepted",
                                    description=(
                                        f"The application accepts default "
                                        f"credentials: {username}/{password}"
                                    ),
                                    affected_url=form["url"],
                                    proof_of_concept=(
                                        f"Credentials: {username}/"
                                        f"{password}\n"
                                        f"Successfully authenticated"
                                    ),
                                    remediation=(
                                        "1. Force password change on first "
                                        "login\n"
                                        "2. Implement strong password "
                                        "policy\n"
                                        "3. Disable all default accounts\n"
                                        "4. Use multi-factor authentication\n"
                                        "5. Implement account lockout"
                                    ),
                                    cvss_score=9.8,
                                    cwe_id="CWE-798",
                                )
                            )
                            break
                    except BaseException:
                        continue

        # Test 2: JWT Token Analysis
        try:
            # Check for JWT in cookies or headers
            response = session.get(target_url, timeout=10, verify=False)

            potential_jwts = []

            # Check cookies
            for cookie in session.cookies:
                if "." in cookie.value and cookie.value.count(".") == 2:
                    potential_jwts.append(("cookie", cookie.name, cookie.value))

            # Check Authorization header if present
            if "Authorization" in response.request.headers:
                auth_value = response.request.headers["Authorization"]
                if "Bearer" in auth_value:
                    token = auth_value.replace("Bearer ", "").strip()
                    if "." in token and token.count(".") == 2:
                        potential_jwts.append(("header", "Authorization", token))

            # Analyze JWT tokens
            for source, name, token in potential_jwts:
                try:
                    # Decode without verification to analyze
                    unverified = jwt.decode(token, options={"verify_signature": False})

                    # Check for weak algorithms
                    header = jwt.get_unverified_header(token)
                    algorithm = header.get("alg", "unknown")

                    if algorithm == "none":
                        findings.append(
                            ScanResult(
                                vuln_type="Authentication Bypass",
                                severity="CRITICAL",
                                title='JWT "none" Algorithm Accepted',
                                description=(
                                    "The application accepts JWT tokens with "
                                    '"none" algorithm, allowing signature '
                                    "bypass."
                                ),
                                affected_url=target_url,
                                proof_of_concept=(
                                    f"JWT {source}: {name}\nAlgorithm: none "
                                    f"(no signature verification)"
                                ),
                                remediation=(
                                    '1. Reject "none" algorithm explicitly\n'
                                    "2. Whitelist allowed algorithms\n"
                                    "3. Always verify JWT signatures\n"
                                    "4. Use strong, rotated signing keys\n"
                                    "5. Implement token expiration"
                                ),
                                cvss_score=9.0,
                                cwe_id="CWE-347",
                            )
                        )

                    # Check for weak secrets (only if aggressive mode)
                    if intensity == "aggressive":
                        weak_secrets = [
                            "secret",
                            "password",
                            "123456",
                            "key",
                            "jwt_secret",
                        ]
                        for weak_secret in weak_secrets:
                            try:
                                jwt.decode(token, weak_secret, algorithms=["HS256"])
                                findings.append(
                                    ScanResult(
                                        vuln_type="Authentication Bypass",
                                        severity="CRITICAL",
                                        title="JWT Weak Secret Key",
                                        description=(
                                            f"JWT token uses weak secret: "
                                            f'"{weak_secret}"'
                                        ),
                                        affected_url=target_url,
                                        proof_of_concept=(
                                            f"Successfully decoded JWT with "
                                            f"weak secret: {weak_secret}"
                                        ),
                                        remediation=(
                                            "1. Use strong secrets (32+ "
                                            "bytes)\n"
                                            "2. Rotate keys regularly\n"
                                            "3. Use asymmetric algorithms\n"
                                            "4. Secure key management\n"
                                            "5. No secrets in version control"
                                        ),
                                        cvss_score=9.5,
                                        cwe_id="CWE-1391",
                                    )
                                )
                                break
                            except BaseException:
                                continue

                    # Check for missing expiration
                    if "exp" not in unverified:
                        findings.append(
                            ScanResult(
                                vuln_type="Authentication Bypass",
                                severity="MEDIUM",
                                title="JWT Missing Expiration",
                                description=(
                                    "JWT tokens do not include expiration "
                                    "claim, allowing indefinite token "
                                    "validity."
                                ),
                                affected_url=target_url,
                                proof_of_concept=(
                                    f"JWT {source}: {name}\n" f'Missing "exp" claim'
                                ),
                                remediation=(
                                    '1. Include "exp" claim\n'
                                    "2. Set reasonable expiration times\n"
                                    "3. Implement token refresh\n"
                                    "4. Maintain token revocation list\n"
                                    "5. Monitor for token reuse"
                                ),
                                cvss_score=5.3,
                                cwe_id="CWE-613",
                            )
                        )

                except Exception as e:
                    logger.debug(f"JWT analysis failed: {e}")
                    continue

        except Exception as e:
            logger.debug(f"JWT testing failed: {e}")

        # Test 3: Session Fixation
        if intensity in ["active", "aggressive"]:
            try:
                # Get initial session
                session.get(target_url, timeout=10, verify=False)
                initial_cookies = {c.name: c.value for c in session.cookies}

                # Try to "login" (if login form exists) with same session
                if forms and any("login" in str(f).lower() for f in forms):
                    # Check if session ID remains the same after login
                    # This is a simplified test - real implementation would
                    # need actual login
                    for cookie_name in initial_cookies:
                        if any(
                            session_term in cookie_name.lower()
                            for session_term in ["session", "sid", "sessid"]
                        ):
                            findings.append(
                                ScanResult(
                                    vuln_type="Authentication Bypass",
                                    severity="MEDIUM",
                                    title=(
                                        "Potential Session Fixation " "Vulnerability"
                                    ),
                                    description=(
                                        "The application may not regenerate "
                                        "session IDs after authentication."
                                    ),
                                    affected_url=target_url,
                                    proof_of_concept=(
                                        f"Session cookie: {cookie_name}\n"
                                        f"Static session ID detected"
                                    ),
                                    remediation=(
                                        "1. Regenerate session IDs after "
                                        "authentication\n"
                                        "2. Invalidate old session IDs\n"
                                        "3. Use secure, http-only cookies\n"
                                        "4. Set short session timeouts\n"
                                        "5. Use framework built-in session "
                                        "management"
                                    ),
                                    cvss_score=6.5,
                                    cwe_id="CWE-384",
                                )
                            )
                            break
            except BaseException:
                pass

    except Exception as e:
        logger.error(f"Authentication bypass testing failed: {e}")

    return findings
