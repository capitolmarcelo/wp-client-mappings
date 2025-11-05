# WordPress Client

A Python client for fetching and mapping WordPress REST API data with flexible mapping rules.

## Installation

```bash
poetry install
```

## Usage

### Command Line

```bash
just fetch https://www.example.com/api/posts
```

Or directly:

```bash
python wordpress_client.py https://www.example.com/api/posts
```

### Python API

```python
from wordpress_client import WordPressClient
import json

client = WordPressClient()
result = client.fetch_and_print_json('https://www.example.com/api/posts')
print(json.dumps(result, indent=2))
```

## Mapping Rules

The mapping system allows you to transform JSON data using a flexible set of rules. Create a mapping file in the `mappings/` directory named after the domain (e.g., `mappings/example.com.json`).

### Basic Rules

#### 1. Simple Key Lookup
Get a value directly from the item:
```json
{
  "title": "name"
}
```
Returns the value at `item['name']`.

#### 2. Nested Path (Dot Notation)
Access nested values using dot notation:
```json
{
  "title": "content.title.rendered"
}
```
Returns `item['content']['title']['rendered']`.

#### 3. OR Pattern (`|`)
Try multiple keys until one exists:
```json
{
  "url": "story_url|url|link"
}
```
Tries `item['story_url']`, then `item['url']`, then `item['link']` until one is found.

Works with nested paths:
```json
{
  "project_id": "community_id|project.id"
}
```

### Array Extraction Rules

#### 4. Array Extraction (`..`)
Extract values from an array of objects:
```json
{
  "tags": "story_tags..name"
}
```
Extracts all `name` values from each object in the `story_tags` array.

Works with nested paths:
```json
{
  "orgs": "limpar.organizations..name"
}
```
Navigates to `limpar.organizations` array, then extracts all `name` values.

#### 5. First Item (`.first()`)
Get the first item from an array:
```json
{
  "thumb": "images.first()"
}
```
Returns the first item from the `images` array.

Works with array extraction:
```json
{
  "thumb": "images..url.first()"
}
```
Extracts all `url` values from `images` array, then returns the first one.

### Transformation Rules

#### 6. CSV Conversion (`.csv()`)
Convert an array to a CSV string:
```json
{
  "tags": "story_tags..name.csv()"
}
```
Converts the array of tag names to a comma-separated string.

#### 7. HTML Sanitization (`.sanitized()`)
Parse and sanitize HTML content:
```json
{
  "body": "content.sanitized()"
}
```
Parses HTML using BeautifulSoup, extracts text, and removes empty lines.

#### 8. String Truncation (`.excerpt(N)`)
Truncate a string to N characters:
```json
{
  "text": "body.excerpt(5000)"
}
```
Returns the first 5000 characters. If truncated, adds `"..."` at the end.

#### 9. CloudFront to S3 URL Conversion (`.from_cloudfront_image()`)
Convert CloudFront image URLs to S3 URLs:
```json
{
  "thumb": "images..url.first().from_cloudfront_image()"
}
```
If the URL contains `cloudfront.net`, converts it to `https://s3.amazonaws.com/{path_after_.net}` format. Otherwise returns the original URL.

### Method Chaining

You can chain transformation methods:

```json
{
  "text": "body.sanitized().excerpt(5000)"
}
```

This will:
1. Get the `body` value
2. Sanitize the HTML (`.sanitized()`)
3. Truncate to 5000 characters (`.excerpt(5000)`)

You can also chain with CloudFront conversion:
```json
{
  "thumb": "images..url.first().from_cloudfront_image()"
}
```

## Example Mapping File

```json
{
  "title": "title.rendered",
  "url": "link",
  "external_id": "id",
  "project_id": "community_id|project.id",
  "orgs": "limpar.organizations..name",
  "tags": "class_list.csv()",
  "people": "people..name",
  "thumb": "jetpack_featured_media_url",
  "datetime": "date",
  "updated_at": "modified",
  "body": "body",
  "text": "body.sanitized().excerpt(5000)"
}
```

## Output Format

The client returns a JSON object with three keys:

- `data`: The original JSON data from the URL
- `mapping`: The mapping configuration used
- `mapped_data`: The transformed data using the mapping rules

## Error Handling

The client gracefully handles errors:

1. **Invalid URL**: Validates URL format (must include `http://` or `https://`)
2. **Missing Mapping File**: Returns error if mapping file doesn't exist for the domain
3. **Unreachable Endpoint**: Handles connection errors, timeouts, and HTTP errors
4. **Invalid JSON**: Validates JSON response format

## Dependencies

- `requests`: HTTP client library
- `beautifulsoup4`: HTML parsing and sanitization

## License

[Your License Here]

