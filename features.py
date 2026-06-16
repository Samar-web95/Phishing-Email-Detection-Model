import re
import urllib.parse

# List of common urgent/phishing keywords
URGENT_KEYWORDS = [
    "urgent", "immediate", "action required", "verify", "suspend", "alert", 
    "unauthorized", "restrict", "expire", "billing failure", "security update",
    "password reset", "unusual activity", "locked", "compromised", "login request",
    "claim reward", "win money", "tax refund", "refund notice", "official notice",
    "unauthorized login", "restore access", "confirm your account"
]

# Suspicious TLDs
SUSPICIOUS_TLDS = {".xyz", ".cc", ".info", ".biz", ".net", ".org", ".click", ".link"}

# Suspicious keywords in sender email domain
SUSPICIOUS_DOMAIN_WORDS = ["support", "security", "verify", "login", "secure", "billing", "invoice", "admin", "alert", "portal"]

def extract_domain_features(sender):
    """
    Extracts features from the sender's email address.
    """
    if not sender or "@" not in sender:
        return {
            "is_suspicious_tld": 1,
            "has_suspicious_domain_word": 1,
            "is_free_mail": 0
        }
    
    sender = sender.lower().strip()
    try:
        local, domain = sender.split("@", 1)
    except ValueError:
        return {
            "is_suspicious_tld": 1,
            "has_suspicious_domain_word": 1,
            "is_free_mail": 0
        }
    
    # Check for suspicious TLDs
    is_suspicious_tld = 0
    for tld in SUSPICIOUS_TLDS:
        if domain.endswith(tld):
            is_suspicious_tld = 1
            break
            
    # Check for suspicious domain words
    has_suspicious_domain_word = 0
    # Split domain into parts to avoid substring matches in legit names (e.g. "supporting")
    parts = re.split(r'[^a-zA-Z0-9]', domain)
    for word in SUSPICIOUS_DOMAIN_WORDS:
        if word in parts or any(word in part for part in parts if part not in ["gmail", "yahoo", "outlook", "hotmail"]):
            has_suspicious_domain_word = 1
            break
            
    # Check if from free email services (often used for simple scams, but legit for personal mail)
    is_free_mail = 1 if any(free in domain for free in ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "aol.com", "icloud.com"]) else 0
    
    return {
        "is_suspicious_tld": is_suspicious_tld,
        "has_suspicious_domain_word": has_suspicious_domain_word,
        "is_free_mail": is_free_mail
    }

def extract_url_features(body):
    """
    Extracts URL features from the email body.
    """
    if not body:
        return {
            "url_count": 0,
            "has_ip_url": 0,
            "has_http_instead_of_https": 0
        }
    
    # Find all URLs
    urls = re.findall(r'https?://[^\s<>"]+|www\.[^\s<>"]+', body, re.IGNORECASE)
    url_count = len(urls)
    
    has_ip_url = 0
    has_http_instead_of_https = 0
    
    for url in urls:
        if url.lower().startswith("http://"):
            has_http_instead_of_https = 1
        
        # Check if URL contains an IP address
        # Parse out host
        parsed = urllib.parse.urlparse(url)
        host = parsed.netloc or parsed.path.split('/')[0]
        # Regex for IPv4
        if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(:\d+)?$', host):
            has_ip_url = 1
            
    return {
        "url_count": url_count,
        "has_ip_url": has_ip_url,
        "has_http_instead_of_https": has_http_instead_of_https
    }

def extract_text_features(subject, body):
    """
    Extracts text-related heuristic features from subject and body.
    """
    subject = subject or ""
    body = body or ""
    
    # Check if subject is all caps (often used for urgency)
    subject_cleaned = re.sub(r'[^a-zA-Z]', '', subject)
    subject_all_caps = 1 if subject_cleaned and subject_cleaned.isupper() else 0
    
    # Count urgent keywords
    combined_text = (subject + " " + body).lower()
    urgent_word_count = 0
    for keyword in URGENT_KEYWORDS:
        # Use regex to find whole phrase/word matches
        matches = re.findall(r'\b' + re.escape(keyword) + r'\b', combined_text)
        urgent_word_count += len(matches)
        
    # Check if contains HTML elements
    contains_html = 1 if re.search(r'<[a-z/][^>]*>', combined_text, re.IGNORECASE) else 0
    
    return {
        "subject_all_caps": subject_all_caps,
        "urgent_word_count": urgent_word_count,
        "contains_html": contains_html,
        "subject_length": len(subject),
        "body_length": len(body)
    }

def get_email_features(sender, subject, body):
    """
    Aggregates all extracted features into a single flat dictionary.
    """
    features = {}
    features.update(extract_domain_features(sender))
    features.update(extract_url_features(body))
    features.update(extract_text_features(subject, body))
    return features

# Get list of feature names in order
FEATURE_KEYS = [
    "is_suspicious_tld",
    "has_suspicious_domain_word",
    "is_free_mail",
    "url_count",
    "has_ip_url",
    "has_http_instead_of_https",
    "subject_all_caps",
    "urgent_word_count",
    "contains_html",
    "subject_length",
    "body_length"
]

def get_feature_vector(sender, subject, body):
    """
    Returns a list of numerical features in the standard order.
    """
    feats = get_email_features(sender, subject, body)
    return [feats[k] for k in FEATURE_KEYS]
