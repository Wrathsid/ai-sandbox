import sys
import os

print(f"Python version: {sys.version}")

try:
    print("Importing flask...")
    from flask import Flask
    print("Flask ok")
    
    print("Importing boto3...")
    import boto3
    print("boto3 ok")
    
    print("Importing google.generativeai...")
    import google.generativeai
    print("genai ok")
    
    print("Importing kubernetes...")
    import kubernetes
    print("k8s ok")
    
    print("Importing docker...")
    import docker
    print("docker ok")
    
    print("Importing local modules...")
    sys.path.append(os.getcwd())
    from ai_filter import sanitize_prompt
    print("ai_filter ok")
    
    print("Importing app...")
    import app
    print("app imported")
    
except Exception as e:
    import traceback
    traceback.print_exc()
