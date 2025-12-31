import sys
sys.path.insert(0, 'AI_Sandbox/backend')

from ai_client import is_infrastructure_question

# Test cases
test_prompts = [
    "give a complete infra info",
    "Explain the AWS infrastructure architecture of this sandbox",
    "tell me about the system",
    "what is python",  # should be False
]

print("Testing infrastructure detection:")
print("=" * 50)
for prompt in test_prompts:
    result = is_infrastructure_question(prompt)
    status = "[YES]" if result else "[NO]"
    print(f"{status}: '{prompt}'")
