#!/usr/bin/env python3
"""
Direct test of Groq API for infrastructure guidance
This bypasses all the app.py and frontend complexity
"""

import os
import sys
from dotenv import load_dotenv
from openai import OpenAI

# Load environment
load_dotenv()

# Get Groq credentials
api_key = os.getenv("OPENAI_API_KEY")
base_url = os.getenv("OPENAI_BASE_URL")
model = os.getenv("AI_MODEL", "llama-3.3-70b-versatile")

if not api_key:
    print("ERROR: OPENAI_API_KEY not set in .env")
    sys.exit(1)

# Create Groq client
client = OpenAI(api_key=api_key, base_url=base_url)

#  Test prompt about infrastructure
prompt = """
You are an AI guide for the AI Sandbox platform.

User question: "Explain the overall infrastructure and security "
"architecture of this platform"

Please provide a detailed, educational response about:
- The AWS services used
- The security layers implemented
- The three console system (Home, Red Team, Blue Team)
- How everything works together

Provide this as a conversational response, not JSON. Be detailed and helpful.
"""

print("🚀 Testing Groq API for Infrastructure Guidance...")
print("=" * 60)

try:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful AI assistant "
                                          "expert in cloud security and "
                                          "infrastructure."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3,
        max_tokens=1000
    )

    answer = response.choices[0].message.content

    print("\n✅ GROQ RESPONSE:")
    print("=" * 60)
    print(answer)
    print("=" * 60)
    print("\n✅ Success! Groq is providing intelligent infrastructure guidance")

except Exception as e:
    print(f"\n❌ Error: {e}")
    sys.exit(1)
