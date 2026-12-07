# Reused unchanged from SCSP Music Player V0.4.2.5.1-dev (GPL-3.0); see SOURCE_NOTES.md.
"""Bounded downloader transport: one reusable verified HTTPS connection per worker.
No redirects, no auth bypass. Configured proxies use the original urllib transport.
"""
import http.client
import urllib.error
import urllib.request
from urllib.parse import urlsplit

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): return None

class Response:
    def __init__(self, owner, response):
        self.owner, self.response = owner, response
    def getcode(self): return self.response.status
    def read(self, n): return self.response.read(n)
    def read1(self, n): return self.response.read1(n)
    def __enter__(self): return self
    def __exit__(self, kind, value, trace):
        # A partially read body cannot share a connection with the next request.
        if kind is not None or not self.response.isclosed(): self.owner.close()
        self.response.close()

class DirectTransport:
    def __init__(self, base, connection_factory=None):
        u = urlsplit(base)
        if u.scheme != 'https' or not u.hostname or u.username or u.password:
            raise ValueError('仅支持固定 HTTPS 资源服务器')
        self.origin = (u.scheme, u.hostname, u.port or 443)
        self.prefix = u.path.rstrip('/') + '/'
        self.factory = connection_factory or http.client.HTTPSConnection
        self.connection = None
    def close(self):
        if self.connection is not None:
            self.connection.close(); self.connection = None
    def open(self, url, timeout=20):
        u = urlsplit(url)
        if (u.scheme,u.hostname,u.port or 443) != self.origin or not u.path.startswith(self.prefix) or u.query or u.fragment or u.username or u.password:
            raise ValueError('拒绝非预期资源地址')
        try:
            if self.connection is None:
                self.connection = self.factory(u.hostname,u.port or 443,timeout=timeout)
            self.connection.request('GET',u.path,headers={'Accept-Encoding':'identity','User-Agent':'Python-urllib/3'})
            response = self.connection.getresponse()
            if response.status != 200:
                code, reason, headers = response.status,response.reason,response.headers
                response.close(); self.close()
                raise urllib.error.HTTPError(url,code,reason,headers,None)
            return Response(self,response)
        except Exception:
            self.close(); raise

class ProxyTransport:
    def __init__(self): self.opener=urllib.request.build_opener(NoRedirect())
    def open(self,url,timeout=20): return self.opener.open(url,timeout=timeout)
    def close(self): self.opener.close()

def create_transport(base):
    # Preserve OS/environment proxy routing (including bypass policy handled by urllib).
    proxies=urllib.request.getproxies()
    if any(proxies.get(k) for k in ('http','https','all')): return ProxyTransport()
    return DirectTransport(base)
