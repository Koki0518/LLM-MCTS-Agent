import os
from google import genai

#Read the key from the environment variable 'GEMINI_API_KEY'.
api_key = os.environ.get('GEMINI_API_KEY')

if api_key: 