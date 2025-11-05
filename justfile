# Fetch JSON from a URL and print it
fetch URL:
    python -c "from wordpress_client import WordPressClient; import json; client = WordPressClient(); result = client.fetch_and_print_json('{{URL}}'); print(json.dumps(result, indent=2))"

