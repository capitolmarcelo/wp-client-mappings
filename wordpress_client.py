"""
WordPress API client.
"""

import sys
import json
import re
from pathlib import Path
from urllib.parse import urlparse
import requests
from http_client import HTTPClient
from bs4 import BeautifulSoup


class WordPressClient:
    """Client for interacting with WordPress REST API."""
    
    def __init__(self):
        """Initialize the WordPress client."""
        pass
    
    def fetch_and_print_json(self, url: str) -> dict:
        """
        Fetch JSON from a URL and print it with its mapping.
        
        Args:
            url: URL to fetch JSON from
        
        Returns:
            Dictionary containing data, mapping, and mapped_data
        
        Raises:
            SystemExit: If URL is invalid, mapping file doesn't exist, or endpoint is unreachable
        """
        # Parse URL to extract base domain and validate URL
        parsed = urlparse(url)
        
        # Validate URL format
        if not parsed.scheme or not parsed.netloc:
            print(f"Error: Invalid URL format: {url}", file=sys.stderr)
            print("URL must include scheme (http:// or https://) and domain", file=sys.stderr)
            sys.exit(1)
        
        base_domain = parsed.netloc
        
        # Get data and mapping (both will exit with error messages if they fail)
        data = self._get_data(url)
        mapping = self._get_mapping(base_domain)
        
        # Create result object with data and mapping
        result = {
            "data": data,
            "mapping": mapping,
            "mapped_data": self._get_mapped_data(data, mapping)
        }
        
        return result


    def _get_data(self, url: str) -> dict:
        """
        Fetch JSON data from a URL.
    
        Args:
        url: URL to fetch JSON from
    
        Returns:
        Dictionary containing the JSON data from the URL
    
        Raises:
        SystemExit: If URL is invalid, endpoint is unreachable, or response is not valid JSON
        """
        # Parse URL to extract base URL and path
        parsed = urlparse(url)
    
        # Validate URL has scheme and netloc
        if not parsed.scheme or not parsed.netloc:
            print(f"Error: Invalid URL format: {url}", file=sys.stderr)
            print("URL must include scheme (http:// or https://) and domain", file=sys.stderr)
            sys.exit(1)
        
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        endpoint = parsed.path if parsed.path else '/'
        
        # Add query string if present
        if parsed.query:
            endpoint += f"?{parsed.query}"
        
        # Create HTTP client and fetch with error handling
        try:
            client = HTTPClient(base_url)
            response = client.get(endpoint)
            
            # Raise error if request failed
            response.raise_for_status()
            
        except requests.exceptions.ConnectionError as e:
            print(f"Error: Cannot connect to endpoint: {url}", file=sys.stderr)
            print(f"Connection error: {e}", file=sys.stderr)
            sys.exit(1)
        except requests.exceptions.Timeout as e:
            print(f"Error: Request timed out while connecting to: {url}", file=sys.stderr)
            print(f"Timeout error: {e}", file=sys.stderr)
            sys.exit(1)
        except requests.exceptions.RequestException as e:
            print(f"Error: Request failed for endpoint: {url}", file=sys.stderr)
            print(f"Request error: {e}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"Error: Unexpected error while fetching data: {e}", file=sys.stderr)
            sys.exit(1)
        
        # Parse JSON and return
        try:
            return response.json()
        except json.JSONDecodeError as e:
            print(f"Error: Response is not valid JSON: {e}", file=sys.stderr)
            print(f"Response content: {response.text[:200]}...", file=sys.stderr)
            sys.exit(1)

    def _get_mapping(self, base_domain: str) -> dict:
        """
        Load mapping JSON file for the given base domain.
        
        Args:
            base_domain: Base domain (e.g., 'illinoisanswers.org')
        
        Returns:
            Dictionary containing the mapping JSON data
        
        Raises:
            SystemExit: If mapping file does not exist or contains invalid JSON
        """
        # Get the directory where this script is located
        script_dir = Path(__file__).parent
        mapping_file = script_dir / "mappings" / f"{base_domain}.json"
        
        if not mapping_file.exists():
            print(f"Error: Mapping file not found: {mapping_file}", file=sys.stderr)
            print(f"Expected mapping file for domain: {base_domain}", file=sys.stderr)
            sys.exit(1)
        
        try:
            with open(mapping_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON in mapping file: {mapping_file}", file=sys.stderr)
            print(f"JSON parsing error: {e}", file=sys.stderr)
            sys.exit(1)
        except PermissionError as e:
            print(f"Error: Permission denied reading mapping file: {mapping_file}", file=sys.stderr)
            print(f"Permission error: {e}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"Error reading mapping file: {mapping_file}", file=sys.stderr)
            print(f"Unexpected error: {e}", file=sys.stderr)
            sys.exit(1)

    def _get_mapped_data(self, data: dict, mapping: dict) -> dict:
        """
        Map data using the provided mapping.
        
        Args:
            data: Dictionary containing the data to map
            mapping: Dictionary containing the mapping
        """
        mapped_items = [self._get_mapped_item(item, mapping) for item in data]
        return mapped_items

    def _get_mapped_item(self, item: dict, mapping: dict) -> dict:
        """
        Map an item using the provided mapping.
        
        Args:
            item: Dictionary containing the item to map
            mapping: Dictionary containing the mapping
        """
        return {key: self._get_item_value(item, mapping[key]) for key in mapping}

    def _get_nested_value(self, item: dict, path: str) -> any:
        """
        Get a nested value from item using dot notation path.
        
        Args:
        item: Dictionary to extract value from
        path: Dot-separated path (e.g., "project.id")
        
        Returns:
        The value at the path, or None if path doesn't exist
        """
        keys = path.split('.')
        current = item
        
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        
        return current


    def _handle_or_value(self, item: dict, value: str) -> any:
        """
        Handle OR pattern: if value contains "|", try each key until one exists.
        
        Args:
        item: Dictionary to extract value from
        value: Value string with "|" separated keys (e.g., "story_url|url")
        
        Returns:
        The first value found, or None if none exist
        """
        keys = [key.strip() for key in value.split('|')]
        
        for key in keys:
            # Check if it's a nested path
            if '.' in key:
                result = self._get_nested_value(item, key)
            else:
                result = item.get(key)
            
            if result is not None:
                return result
        
        return None


    def _handle_array_extraction(self, item: dict, value: str) -> list:
        """
        Handle array extraction pattern: "something..else" means get all "else" values from "something" array.
        
        Args:
        item: Dictionary to extract value from
        value: Value string with array extraction pattern (e.g., "images..url")
        
        Returns:
        List of extracted values
        """
        # Split by ".." to get the array path and the key to extract
        parts = value.split('..', 1)
        if len(parts) != 2:
            return []
        
        array_path = parts[0].strip()
        extract_key = parts[1].strip()
        
        # Get the array using nested path
        if '.' in array_path:
            array = self._get_nested_value(item, array_path)
        else:
            array = item.get(array_path)
        
            # If array is not a list, return empty list
        if not isinstance(array, list):
            return []
        
        # Extract values from each object in the array
        extracted_values = []
        for obj in array:
            if isinstance(obj, dict):
                if '.' in extract_key:
                    val = self._get_nested_value(obj, extract_key)
                else:
                    val = obj.get(extract_key)
                
                if val is not None:
                    extracted_values.append(val)
        
        return extracted_values


    def _handle_first_value(self, item: dict, value: str) -> any:
        """
        Handle first value pattern: ".first()" means get first item from the preceding array.
    
        Args:
        item: Dictionary to extract value from
        value: Value string with first() pattern (e.g., "images.first()" or "images..url.first()")
    
        Returns:
        The first item from the array, or None if not an array or empty
        """
        # Remove ".first()" from the end
        base_path = value.replace('.first()', '').strip()
    
        # Get the value using the base path (could be array extraction, nested path, or simple key)
        extracted_value = self._get_item_value(item, base_path)
        
        # If it's a list/array, return the first item
        if isinstance(extracted_value, list):
            return extracted_value[0] if extracted_value else None
    
        # If not an array, return None (or the value itself if you want to handle non-arrays differently)
        return None


    def _handle_excerpt_value(self, item: dict, value: str, previous_value: str = None) -> str:
        """
        Handle excerpt pattern: ".excerpt(N)" means return the first N characters of the string.
    
        Args:
        item: Dictionary to extract value from (if previous_value is None)
        value: Value string with excerpt() pattern (e.g., "body.excerpt(5000)")
        previous_value: Optional string value from a previous transformation (for chaining)
    
        Returns:
        Truncated string with first N characters
        """
        # Extract the number from .excerpt(N) pattern
        match = re.search(r'\.excerpt\((\d+)\)', value)
        if not match:
            # If no number found, return empty string or previous value
            return previous_value if previous_value is not None else ""
        
        max_length = int(match.group(1))
        
        # Get the string value - either from previous_value or from item
        if previous_value is not None:
            string_value = str(previous_value)
        else:
            # Remove .excerpt(N) from the value to get base path
            base_path = re.sub(r'\.excerpt\(\d+\)', '', value).strip()
            extracted_value = self._get_item_value(item, base_path)
            
            if extracted_value is None:
                return ""
            
            string_value = str(extracted_value)
        
        # Truncate to max_length characters and add "..." if truncated
        if len(string_value) <= max_length:
            return string_value
        
        return string_value[:max_length] + "..."


    def _handle_sanitized_value(self, item: dict, value: str) -> str:
        """
        Handle sanitized pattern: ".sanitized()" means parse HTML with BeautifulSoup and sanitize it.
    
        Args:
        item: Dictionary to extract value from
        value: Value string with sanitized() pattern (e.g., "body.sanitized()")
    
        Returns:
        Sanitized text string from HTML content
        """
    
        # Split on .sanitized() to get the base path
        parts = value.split('.sanitized()', 1)
        base_path = parts[0].strip()
    
        # Get the HTML content using the base path
        html_content = self._get_item_value(item, base_path)
    
        if html_content is None:
                    return ""
    
        # Convert to string if not already
        html_content = str(html_content)
    
        # Parse with BeautifulSoup
        soup = BeautifulSoup(html_content, "html.parser")
    
        # Get text with newline separator
        text = soup.get_text(separator="\n")
    
        # Strip leading and trailing whitespace
        sanitized_text = text.strip()
    
        # Remove empty lines and strip each line
        sanitized_text = "\n".join(
        [line.strip() for line in sanitized_text.split("\n") if line.strip()]
        )
    
        return sanitized_text


    def _handle_cloudfront_image(self, item: dict, value: str) -> str:
        """
        Handle cloudfront image pattern: ".from_cloudfront_image()" means convert CloudFront URL to S3 URL.
        
        Args:
            item: Dictionary to extract value from
            value: Value string with from_cloudfront_image() pattern (e.g., "images..url.first().from_cloudfront_image()")
        
        Returns:
            S3 URL if the image is from CloudFront, otherwise the original URL
        """
        # Remove ".from_cloudfront_image()" from the end
        base_path = value.replace('.from_cloudfront_image()', '').strip()
        
        # Get the image URL using the base path (could be any pattern)
        image_url = self._get_item_value(item, base_path)
        
        if image_url is None:
            return ""
        
        # Convert to string if not already
        image_url = str(image_url)
        
        # Check if it's a CloudFront URL and convert to S3 URL
        if image_url and "cloudfront.net" in image_url:
            # Extract the path after .net and convert to S3 URL
            image_url = f"https://s3.amazonaws.com{image_url.split('.net')[-1]}"
        
        return image_url


    def _handle_csv_value(self, item: dict, value: str) -> str:
        """
        Handle CSV conversion pattern: ".csv()" means convert the preceding array value to CSV.
    
        Args:
        item: Dictionary to extract value from
        value: Value string with csv() pattern (e.g., "tags.csv()" or "story_tags..name.csv()")
    
        Returns:
        CSV string representation of the array, or empty string if not an array
        """
        import csv
        from io import StringIO
    
        # Remove ".csv()" from the end
        base_path = value.replace('.csv()', '').strip()
    
        # Get the value using the base path (recursively call get_item_value to handle all patterns)
        # This is safe because we've already stripped the .csv() pattern, so no infinite recursion
        extracted_value = self._get_item_value(item, base_path)
    
        # Convert to CSV if it's a list
        if isinstance(extracted_value, list):
            if not extracted_value:
                return ""
            
            # Convert all items to strings
            string_values = [str(v) for v in extracted_value]
            
            # Create CSV string
            output = StringIO()
            writer = csv.writer(output)
            writer.writerow(string_values)
            return output.getvalue().strip()
        
        # If not a list, return empty string or convert single value
        if extracted_value is None:
            return ""
        
        # If it's a single value, convert it to string
        return str(extracted_value)


    def _get_item_value(self, item: dict, value: str) -> any:
        """
        Get a value from item using the value string, handling special patterns.
    
        Rules:
        1. If value contains "|", try each key split by "|" until one exists
        2. If value contains "..", extract all values from array at the key
        3. If value ends with ".first()", get the first value from array extraction
        4. If value ends with ".csv()", convert the preceding array value to CSV
        5. If value contains ".sanitized()", parse HTML with BeautifulSoup and sanitize it
        6. If value contains ".excerpt(N)", return the first N characters of the string
        7. If value ends with ".from_cloudfront_image()", convert CloudFront URL to S3 URL
    
        Args:
        item: Dictionary containing the item to extract value from
        value: Value string that may contain special patterns
    
        Returns:
        The extracted value, or None if not found
        """
        if not value:
            return None
        
        # Check for method chaining patterns (sanitized and excerpt)
        # Handle chaining: body.sanitized().excerpt(5000)
        # Process from left to right: sanitized first, then excerpt
        
        # Check for .excerpt() pattern (can be standalone or chained)
        excerpt_match = re.search(r'\.excerpt\(\d+\)', value)
        if excerpt_match:
            # Check if there's .sanitized() before .excerpt()
            if '.sanitized()' in value:
                # Handle chaining: body.sanitized().excerpt(5000)
                parts = value.split('.sanitized()', 1)
                base_path = parts[0].strip()
                
                # Get sanitized text
                sanitized_result = self._handle_sanitized_value(item, f"{base_path}.sanitized()")
                
                # Apply excerpt to sanitized result
                if len(parts) > 1 and parts[1].strip():
                    # The remaining part contains .excerpt(N)
                    excerpt_result = self._handle_excerpt_value(item, parts[1].strip(), previous_value=sanitized_result)
                    return excerpt_result
                
                return sanitized_result
            else:
                # Standalone excerpt
                return self._handle_excerpt_value(item, value)
        
        # Rule 5: Check for .sanitized() pattern (standalone, no excerpt after)
        if '.sanitized()' in value:
            parts = value.split('.sanitized()', 1)
            base_path = parts[0].strip()
            
            # Get sanitized text
            sanitized_result = self._handle_sanitized_value(item, f"{base_path}.sanitized()")
            
            # If there are more methods after sanitized (but not excerpt, which we handled above)
            if len(parts) > 1 and parts[1].strip():
                # For now, return sanitized text
                # Additional chaining can be added here as needed
                return sanitized_result
            
            return sanitized_result
        
        # Rule 6: Check for .from_cloudfront_image() pattern
        if value.endswith('.from_cloudfront_image()'):
            return self._handle_cloudfront_image(item, value)
        
        # Rule 4: Check for .csv() pattern (check before other patterns to handle csv conversion)
        if value.endswith('.csv()'):
            return self._handle_csv_value(item, value)
        
        # Rule 3: Check for .first() pattern (before processing other patterns)
        if value.endswith('.first()'):
            return self._handle_first_value(item, value)
        
        # Rule 2: Check for array extraction pattern (..)
        if '..' in value:
            return self._handle_array_extraction(item, value)
        
        # Rule 1: Check for OR pattern (|)
        if '|' in value:
            return self._handle_or_value(item, value)
        
        # Default: simple key lookup or nested path
        if '.' in value:
            return self._get_nested_value(item, value)
        else:
            return item.get(value)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python wordpress_client.py <url>", file=sys.stderr)
        sys.exit(1)
    
    url = sys.argv[1]
    client = WordPressClient()
    result = client.fetch_and_print_json(url)
    print(json.dumps(result, indent=2))

