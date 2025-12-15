try:
    from google.ai.generativelanguage_v1beta.types import GoogleSearch
    print("Found GoogleSearch in types")
except ImportError:
    print("Not found in types")

import google.generativeai as genai
print("GenAI version:", genai.__version__)
