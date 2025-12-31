
import asyncio
import os
import litellm
from litellm import acompletion

# Configure environment to match Skyvern's setup
os.environ["OLLAMA_API_BASE"] = "http://69.223.51.73:11434"

async def test_llm():
    print("Testing Litellm with Ollama...")
    try:
        response = await acompletion(
            model="ollama/qwen3-vl:8b",
            messages=[
                {"role": "user", "content": """Identify actions to help user progress towards the user goal using the DOM elements given in the list and the screenshot of the website.
Include only the elements that are relevant to the user goal, without altering or imagining new elements.
Accurately interpret and understand the functional significance of SVG elements based on their shapes and context within the webpage.
Use the user details to fill in necessary values. Always satisfy required fields if the field isn't already filled in. Don't return any action for the same field, if this field is already filled in and the value is the same as the one you would have filled in.
MAKE SURE YOU OUTPUT VALID JSON. No text before or after JSON, no trailing commas, no comments (//), no unnecessary quotes, etc.
Each interactable element is tagged with an ID. Avoid taking action on a disabled element when there is an alternative action available.
If you see any information in red in the page screenshot, this means a condition wasn't satisfied by the previous actions. Try to fix the condition by changing the values in the fields.
"""}
            ],
            api_base="http://69.223.51.73:11434"
        )
        print("\n--- Response Object ---")
        print(response)
        print("\n--- Content ---")
        print(f"Content: '{response.choices[0].message.content}'")
        
        # Check for extra fields
        if hasattr(response.choices[0].message, 'reasoning'):
            print(f"Reasoning (attr): {response.choices[0].message.reasoning}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_llm())
