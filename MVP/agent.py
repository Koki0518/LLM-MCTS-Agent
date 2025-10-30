import os
import google.generativeai as gen

#Read the key from the environment variable 'GEMINI_API_KEY'.
api_key = os.environ.get('GEMINI_API_KEY')

if api_key: 
    gen.configure(api_key = api_key)
    print("The Gemini API key configuration has been successfully completed")

    try:
        model = gen.GenerativeModel('gemini-2.5-flash') # または 'gemini-1.5-pro'
        response = model.generate_content("Hello. Where is the University of Essex")
        print("Response from Gemini:", response.text)
    except Exception as e:
        print(f"API call error: {e}")
        print("Verify that the API key is correct and that the environment variables are set")

else:
    print("Error: The environment variable 'GEMINI_API_KEY' was not found")