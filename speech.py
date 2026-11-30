from ollama import chat

response = chat(
    model='lfm3-omni:2b',
    messages=[{'role': 'user', 'content': 'Hello!'}],
)
print(response)