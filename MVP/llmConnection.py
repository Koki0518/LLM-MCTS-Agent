#An interface class for managing connections to the LLM.

import os
import google.generativeai as gen

class LLMConnection:
    def __init__(self, llm = 'gemini-2.5-flash-lite'):
        self.model = None
        self.model_name = llm
        #Read the key from the environment variable 'GEMINI_API_KEY'.
        api_key = os.environ.get('GEMINI_API_KEY')
        self.safety_settings = [
            {
                "category": "HARM_CATEGORY_HARASSMENT",
                "threshold": "BLOCK_NONE"
            },
            {
                "category": "HARM_CATEGORY_HATE_SPEECH",
                "threshold": "BLOCK_NONE"
            },
            {
                "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                "threshold": "BLOCK_NONE"
            },
            {
                "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                "threshold": "BLOCK_NONE"
            },
        ]
        if api_key: 
            gen.configure(api_key = api_key)
            print("The Gemini API key configuration has been successfully completed")
            try:
                self.model = gen.GenerativeModel(self.model_name) 
                print(f"'{self.model_name}' is configured")
            except Exception as e:
                print(f"Model initialisation error: {e}")
                print(f"Failed to configure '{self.model_name}'")
                raise ConnectionError(f"Failed to configure'{self.model_name}'")
        else:
            print("Error: The environment variable 'GEMINI_API_KEY' was not found")
            raise ValueError("GEMINI_API_KEY environment variables not set")
        
    def generate_text(self, prompt: str) -> str|None: #Return str or None
        if not self.model:
            print("model is not initialised")
            return None
        try:
            response = self.model.generate_content(prompt, safety_settings=self.safety_settings)
            return response.text
        except Exception as e:
            print(f"API call error: {e}")
            print("Verify that the API key is correct and that the environment variables are set")
            return None
'''
#Test
if __name__ == '__main__':
    try:
        my_agent = agent(llm = 'gemini-2.5-flash')
        test_prompt = "Hello. Where is the University of Essex?"
        response_text = my_agent.generate_text(test_prompt)
        if response_text:
            print(response_text)
        else:
            print("Failed to get a response")
    except (ValueError, ConnectionError) as e:
        print(f"Failed to initialise agent: {e}")
'''