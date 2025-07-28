import google.generativeai as genai

# Configure Gemini API (paste your key below)
genai.configure(api_key="AIzaSyD4QTvKZmtHFC8HS3ryx5ocEg0ggGSidgk")

def ask_gemini(prompt):
    try:
        model = genai.GenerativeModel('models/gemini-1.5-flash')
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"❌ Gemini API Error: {e}"

# Optional fallback
def fallback_response(user_input):
    user_input = user_input.lower()

    if "1 to 10" in user_input:
        return "```python\\nfor i in range(1, 11):\\n    print(i)\\n```"
    elif "file" in user_input:
        return "```python\\nwith open('file.txt', 'r') as f:\\n    print(f.read())\\n```"
    else:
        return "Sorry, I didn't understand."

# Example call (you can delete this part and call from your UI/app instead)
if __name__ == "__main__":
    while True:
        q = input("Ask: ")
        if q.lower() in {"exit", "quit"}:
            break
        print("Gemini:", ask_gemini(q))
