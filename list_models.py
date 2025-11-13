import google.generativeai as genai
import os

# Make sure your API key is set
api_key = "AIzaSyBfr24Viv1vQXJz5DHk6GOIlpKAfRMvogo"
if not api_key:
    raise RuntimeError("GOOGLE_API_KEY is not set")

genai.configure(api_key=api_key)

print("Fetching available models...\n")
models = genai.list_models()

for m in models:
    print(m.name)
    print("  Supported methods:", m.supported_generation_methods)
    print()