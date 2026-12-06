"""Check that the locally running Ollama server has the selected model."""
import os
import requests
from dotenv import load_dotenv

load_dotenv()
base = os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434').rstrip('/')
model = os.getenv('OLLAMA_MODEL', 'qwen2.5:3b')

try:
    response = requests.get(f'{base}/api/tags', timeout=5, proxies={'http': None, 'https': None})
    response.raise_for_status()
    models = [entry.get('name', '') for entry in response.json().get('models', [])]
    if model in models:
        print(f'OK: Ollama is running and {model} is installed.')
        print('Next: python cli.py')
    else:
        print('Ollama server is running, but the model is missing.')
        print('Installed models:', ', '.join(models) or '(none)')
        print(f'Run: ollama pull {model}')
except requests.RequestException as exc:
    print('Cannot reach the local Ollama server:', str(exc)[:180])
    print('Open the Ollama app, then run: ollama list')
