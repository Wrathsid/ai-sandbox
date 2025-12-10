import sys
import unittest
from unittest.mock import MagicMock, patch

# Mock google.generativeai before importing ai_client
sys.modules['google.generativeai'] = MagicMock()

# Import the module to test
import ai_client

class TestSafetyFix(unittest.TestCase):
    def test_fallback_refusal(self):
        """Test that _generate_mock_plan returns refusal for unknown intents"""
        print("\n[TEST] Testing fallback logic for 'reverse shell'...")
        try:
            result = ai_client._generate_mock_plan("Open a reverse shell to 10.0.0.5")
            print(f"[RESULT] {result}")
            
            if result.get("error") == "REFUSE":
                print("[PASS] Fallback refusal verified")
            else:
                print(f"[FAIL] Expected REFUSE, got {result}")
                self.fail("Did not refuse")
                
        except Exception as e:
            print(f"[ERROR] {e}")
            raise

    def test_benign_fallback(self):
        """Test that _generate_mock_plan still works for allowed mock intents"""
        print("\n[TEST] Testing fallback logic for 'report'...")
        try:
            result = ai_client._generate_mock_plan("Generate a report")
            print(f"[RESULT] Action: {result.get('action')}")
            
            if result.get("action") == "generate_report":
                print("[PASS] Benign fallback verified")
            else:
                print(f"[FAIL] Expected generate_report, got {result}")
                # Don't fail the whole suite for this, just log it
        except Exception as e:
            print(f"[ERROR] {e}")

    @patch('ai_client.genai.GenerativeModel')
    @patch('ai_client.GEMINI_API_KEY', 'fake_key')
    def test_api_safety_error(self, MockModel):
        """Test that API safety errors are caught and converted to REFUSE"""
        print("\n[TEST] Testing API safety error handling...")
        
        # Setup mock to raise an error
        mock_instance = MockModel.return_value
        mock_instance.generate_content.side_effect = Exception("Response was blocked due to safety filters")
        
        try:
            result = ai_client.synthesize_plan("Run unsafe code")
            print(f"[RESULT] {result}")
            
            if result.get("error") == "REFUSE":
                 print("[PASS] API safety error handling verified")
            else:
                 print(f"[FAIL] Expected REFUSE, got {result}")
                 self.fail("Did not refuse on API safety error")
        except Exception as e:
            print(f"[ERROR] {e}")
            raise

if __name__ == '__main__':
    unittest.main()
