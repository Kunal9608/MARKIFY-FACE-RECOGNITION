import urllib.request
import urllib.parse
import json

FAST2SMS_API_KEY = "mdv9BeD0J8a7rqLy5XfsPUj1GlAQY4zCigph6OwIoFtbVH3WxZTmAu6ICfwJWB0g9US2sxpkHhKMoji7"
clean_number = "9006964947"
url = "https://www.fast2sms.com/dev/bulkV2"
sms_body = "Markify AI: Hello Khalikur (EMP-KHALIK), your attendance is marked for 2026-03-24 at 10:00:00."

data = urllib.parse.urlencode({
    'route': 'q',
    'message': sms_body,
    'language': 'english',
    'flash': 0,
    'numbers': clean_number
}).encode('ascii')

req = urllib.request.Request(url, data=data)
req.add_header("authorization", FAST2SMS_API_KEY)

try:
    print("Sending API request to Fast2SMS...")
    with urllib.request.urlopen(req) as response:
        res_data = response.read()
        print("API Response:", res_data.decode('utf-8'))
except Exception as e:
    import urllib.error
    if isinstance(e, urllib.error.HTTPError):
        print(f"HTTPError: {e.code}")
        print("Error Body:", e.read().decode('utf-8'))
    else:
        print("Error:", str(e))
