# Part 2: Burp Suite Workflow Guide

## A) START
1.  **Open Burp Suite** (Community or Pro).
2.  Go to **Proxy** tab -> **Intercept** sub-tab.
3.  Click **Open Browser** (this opens Burp's pre-configured Chromium browser).
4.  In the opened browser, navigate to your S3 Static Website URL: `<S3-STATIC-WEBSITE-URL>` (Replace with your actual URL).

## B) CAPTURE REQUESTS
1.  **Intercept On/Off**:
    -   In **Proxy -> Intercept**, click "Intercept is on" to toggle it.
    -   **ON**: Requests pause here for you to edit/view before sending.
    -   **OFF**: Traffic flows freely, but is still logged in HTTP History.
2.  **Capture a Request**:
    -   Ensure Intercept is **ON**.
    -   In the browser, type a prompt (e.g., "Hello") and click Submit.
    -   Burp will pop up showing the captured `POST /api/v1/prompt` request.
3.  **Forward/Drop**:
    -   **Forward**: Sends the request to the server.
    -   **Drop**: Discards the request.

## C) ANALYZE HTTP HISTORY
1.  Go to **Proxy -> HTTP History**.
2.  Look for requests to your ALB domain.
3.  **Inspect**:
    -   **Method**: `POST` for prompts, `GET` for status/logs.
    -   **URL**: `/api/v1/prompt`, `/api/v1/jobs`.
    -   **Status**: `201 Created`, `200 OK`, `403 Forbidden`.
    -   **Request Headers**: Check `Origin`, `Referer`, `Content-Type`.
    -   **Response Body**: Check the JSON response for sensitive info.

## D) SEND TO REPEATER (Testing)
1.  Right-click a request in HTTP History (e.g., the `POST /api/v1/prompt` request).
2.  Select **Send to Repeater** (or Ctrl+R).
3.  Go to the **Repeater** tab.
4.  **Test Cases**:
    -   **Modify Prompt**: Change `"prompt": "Hello"` to `"prompt": "malicious code"`. Click **Send**.
    -   **Malformed JSON**: Remove a closing brace `}`. Click **Send**. Expect `400 Bad Request`.
    -   **HTTP Verb Tampering**: Change `POST` to `PUT` or `DELETE` in the request line. Click **Send**. Expect `405 Method Not Allowed`.
    -   **Empty Body**: Delete the JSON body. Click **Send**.
    -   **XSS Attempt**: Try `"prompt": "<script>alert(1)</script>"`. See if it's reflected in the response or logs.

## E) OPTIONAL (Safe Tests)
-   **Invalid IDs**: Change URL to `/api/v1/logs/fake123`. Expect `404 Not Found`.
-   **CORS**: Change `Origin` header to `http://evil.com`. Check if `Access-Control-Allow-Origin` reflects it (if so, CORS might be too permissive).
