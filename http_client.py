"""
Simple JSON HTTP client using requests library.
Provides methods for GET, POST, PUT, PATCH, and DELETE operations.
"""

import requests
from typing import Optional, Dict, Any


class HTTPClient:
    """A simple JSON HTTP client wrapper around requests library."""
    
    def __init__(
        self,
        base_url: str,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ):
        """
        Initialize the HTTP client.
        
        Args:
            base_url: Base URL for all requests
            headers: Optional default headers (will include Content-Type: application/json)
            timeout: Optional timeout in seconds for requests
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        
        # Set default headers with JSON content type
        self.headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        if headers:
            self.headers.update(headers)
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> requests.Response:
        """
        Make an HTTP request.
        
        Args:
            method: HTTP method (GET, POST, PUT, PATCH, DELETE)
            endpoint: API endpoint (will be appended to base_url)
            json_data: Optional JSON data to send in request body
            params: Optional query parameters
            headers: Optional additional headers (merged with default headers)
        
        Returns:
            Response object from requests library
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        # Merge headers
        request_headers = self.headers.copy()
        if headers:
            request_headers.update(headers)
        
        response = requests.request(
            method=method,
            url=url,
            json=json_data,
            params=params,
            headers=request_headers,
            timeout=self.timeout
        )
        
        return response
    
    def get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> requests.Response:
        """
        Perform a GET request.
        
        Args:
            endpoint: API endpoint
            params: Optional query parameters
            headers: Optional additional headers
        
        Returns:
            Response object
        """
        return self._make_request('GET', endpoint, params=params, headers=headers)
    
    def post(
        self,
        endpoint: str,
        json_data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> requests.Response:
        """
        Perform a POST request.
        
        Args:
            endpoint: API endpoint
            json_data: Optional JSON data to send in request body
            params: Optional query parameters
            headers: Optional additional headers
        
        Returns:
            Response object
        """
        return self._make_request('POST', endpoint, json_data=json_data, params=params, headers=headers)
    
    def put(
        self,
        endpoint: str,
        json_data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> requests.Response:
        """
        Perform a PUT request.
        
        Args:
            endpoint: API endpoint
            json_data: Optional JSON data to send in request body
            params: Optional query parameters
            headers: Optional additional headers
        
        Returns:
            Response object
        """
        return self._make_request('PUT', endpoint, json_data=json_data, params=params, headers=headers)
    
    def patch(
        self,
        endpoint: str,
        json_data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> requests.Response:
        """
        Perform a PATCH request.
        
        Args:
            endpoint: API endpoint
            json_data: Optional JSON data to send in request body
            params: Optional query parameters
            headers: Optional additional headers
        
        Returns:
            Response object
        """
        return self._make_request('PATCH', endpoint, json_data=json_data, params=params, headers=headers)
    
    def delete(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> requests.Response:
        """
        Perform a DELETE request.
        
        Args:
            endpoint: API endpoint
            params: Optional query parameters
            headers: Optional additional headers
        
        Returns:
            Response object
        """
        return self._make_request('DELETE', endpoint, params=params, headers=headers)

