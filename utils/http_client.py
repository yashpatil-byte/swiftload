"""
HTTP client utilities for downloads.

Wrapper around requests library with error handling and logging.
"""

import logging
from typing import Dict, Optional, Any
import requests
from requests import Response

logger = logging.getLogger(__name__)


class HTTPError(Exception):
    """HTTP request error."""
    
    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class HTTPClient:
    """
    HTTP client for making download requests.
    
    Provides HEAD and GET methods with error handling and connection pooling.
    """
    
    def __init__(
        self,
        timeout: int = 30,
        user_agent: str = "SwiftLoad/1.0"
    ):
        """
        Initialize HTTP client.
        
        Args:
            timeout: Request timeout in seconds
            user_agent: User-Agent header value
        """
        self.timeout = timeout
        self.user_agent = user_agent
        
        # Create session for connection pooling
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': user_agent
        })
        
        logger.debug(f"HTTPClient initialized: timeout={timeout}s")
    
    def head(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None
    ) -> Response:
        """
        Make HEAD request to get file metadata.
        
        Args:
            url: URL to request
            headers: Optional additional headers
            
        Returns:
            Response object
            
        Raises:
            HTTPError: If request fails
        """
        try:
            logger.debug(f"HEAD request: {url}")
            
            response = self.session.head(
                url,
                headers=headers,
                timeout=self.timeout,
                allow_redirects=True
            )
            
            response.raise_for_status()
            
            logger.debug(
                f"HEAD response: {response.status_code}, "
                f"headers={dict(response.headers)}"
            )
            
            return response
            
        except requests.exceptions.Timeout as e:
            raise HTTPError(f"Request timeout: {e}")
        except requests.exceptions.ConnectionError as e:
            raise HTTPError(f"Connection error: {e}")
        except requests.exceptions.HTTPError as e:
            raise HTTPError(
                f"HTTP error: {e}",
                status_code=response.status_code if response else None
            )
        except Exception as e:
            raise HTTPError(f"Unexpected error: {e}")
    
    def get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        stream: bool = False
    ) -> Response:
        """
        Make GET request to download file.
        
        Args:
            url: URL to download
            headers: Optional additional headers (e.g., Range)
            stream: Whether to stream response
            
        Returns:
            Response object
            
        Raises:
            HTTPError: If request fails
        """
        try:
            logger.debug(
                f"GET request: {url}, headers={headers}, stream={stream}"
            )
            
            response = self.session.get(
                url,
                headers=headers,
                timeout=self.timeout,
                stream=stream,
                allow_redirects=True
            )
            
            response.raise_for_status()
            
            logger.debug(f"GET response: {response.status_code}")
            
            return response
            
        except requests.exceptions.Timeout as e:
            raise HTTPError(f"Request timeout: {e}")
        except requests.exceptions.ConnectionError as e:
            raise HTTPError(f"Connection error: {e}")
        except requests.exceptions.HTTPError as e:
            raise HTTPError(
                f"HTTP error: {e}",
                status_code=response.status_code if response else None
            )
        except Exception as e:
            raise HTTPError(f"Unexpected error: {e}")
    
    def close(self) -> None:
        """Close session and release connections."""
        if self.session:
            self.session.close()
            logger.debug("HTTP session closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False

