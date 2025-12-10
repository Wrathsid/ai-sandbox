import sys
try:
    import pydantic
    print(f"Pydantic version: {pydantic.VERSION}")
except Exception as e:
    print(f"Pydantic failed: {e}")
