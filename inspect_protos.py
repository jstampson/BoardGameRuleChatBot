import google.generativeai as genai
print([x for x in dir(genai.protos) if 'Search' in x])
