import google.generativeai as genai
try:
    print(genai.protos.Tool.DESCRIPTOR.fields_by_name['google_search'].message_type.name)
except Exception as e:
    print(e)
