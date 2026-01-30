import hashlib
import hmac
import datetime
import json
from urllib.parse import quote

class VolcengineSigner:
    def __init__(self, access_key, secret_key, region="cn-north-1", service="cv", host="visual.volcengineapi.com"):
        self.access_key = access_key
        self.secret_key = secret_key
        self.region = region
        self.service = service
        self.host = host

    def get_signature(self, method, path, query_params, body, content_type="application/json"):
        now = datetime.datetime.utcnow()
        date = now.strftime("%Y%m%d")
        timestamp = now.strftime("%Y%m%dT%H%M%SZ")

        # 1. Canonical Request
        canonical_method = method.upper()
        canonical_uri = path
        
        # Sort and encode query parameters
        sorted_params = sorted(query_params.items())
        canonical_query_string = "&".join([f"{quote(k, safe='')}={quote(str(v), safe='')}" for k, v in sorted_params])
        
        # Headers
        headers = {
            "host": self.host,
            "x-date": timestamp,
            "content-type": content_type
        }
        # Add X-Content-Sha256
        body_bytes = body.encode("utf-8") if body else b""
        content_sha256 = hashlib.sha256(body_bytes).hexdigest()
        headers["x-content-sha256"] = content_sha256

        sorted_headers = sorted(headers.items())
        canonical_headers = "\n".join([f"{k}:{v}" for k, v in sorted_headers]) + "\n"
        signed_headers = ";".join([k for k, v in sorted_headers])

        canonical_request = "\n".join([
            canonical_method,
            canonical_uri,
            canonical_query_string,
            canonical_headers,
            signed_headers,
            content_sha256
        ])

        # 2. String to Sign
        algorithm = "HMAC-SHA256"
        credential_scope = f"{date}/{self.region}/{self.service}/request"
        string_to_sign = "\n".join([
            algorithm,
            timestamp,
            credential_scope,
            hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        ])

        # 3. Signing Key
        # Note: Volcengine signature key derivation might use a prefix. 
        # Common V4 uses "AWS4" + secret. Volcengine might use "VOLC" + secret or just secret.
        # Here we use the secret key directly as the initial key material.
        # If 403 occurs, check if a prefix like "VOLC" or "VOLCANIC" is needed before secret_key.
        k_date = hmac.new(self.secret_key.encode("utf-8"), date.encode("utf-8"), hashlib.sha256).digest()
        k_region = hmac.new(k_date, self.region.encode("utf-8"), hashlib.sha256).digest()
        k_service = hmac.new(k_region, self.service.encode("utf-8"), hashlib.sha256).digest()
        k_signing = hmac.new(k_service, b"request", hashlib.sha256).digest()

        # 4. Signature
        signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

        # Authorization Header
        authorization = f"{algorithm} Credential={self.access_key}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}"

        return {
            "Authorization": authorization,
            "X-Date": timestamp,
            "X-Content-Sha256": content_sha256,
            "Content-Type": content_type
        }

def make_request(method, url, headers, body=None):
    import urllib.request
    import urllib.error
    
    req = urllib.request.Request(url, method=method)
    for k, v in headers.items():
        req.add_header(k, v)
    
    data = body.encode('utf-8') if body else None
    
    try:
        with urllib.request.urlopen(req, data=data) as response:
            return response.read().decode('utf-8')
    except urllib.error.HTTPError as e:
        return e.read().decode('utf-8')
    except urllib.error.URLError as e:
        return f'{{"error": "URLError", "reason": "{str(e.reason)}"}}'
    except Exception as e:
        return f'{{"error": "UnknownError", "reason": "{str(e)}"}}'
