# import requests
# import json

# # Your Access Token
# api_key = "ak-20b3019f2f13dc99c9c1ba95998d2674b7c65e8a"

# # API endpoint URL
# api_url = "https://json.astrologyapi.com/v1/western_horoscope"

# # Request data
# data = {
#         "day": 5,
#         "month": 10,
#         "year": 1995,
#         "hour": 16,
#         "min": 11,
#         "lat": 19.076,
#         "lon": 72.8777,
#         "tzone": 5.3,
#         "house_type": "placidus",
#         "is_asteroids": "false"
#     }

# headers = {
#     'x-astrologyapi-key': api_key,
#     'Content-Type': 'application/json'
#     # Add 'Accept-Language': '<language_code>' if needed
# }

# try:
#     response = requests.post(api_url, headers=headers, json=data)
#     response.raise_for_status()  # Raise an exception for bad status codes (4xx or 5xx)

#     # Process the response
#     response_data = response.json()
#     print(json.dumps(response_data, indent=4))

# except requests.exceptions.RequestException as e:
#     print(f"Error making API request: {e}")
#     if hasattr(e, 'response') and e.response is not None:
#         try:
#             print(f"Error response: {e.response.json()}")
#         except json.JSONDecodeError:
#              print(f"Error response (non-JSON): {e.response.text}")

import requests
import json

# Your Access Token
api_key = "ak-20b3019f2f13dc99c9c1ba95998d2674b7c65e8a"


# API endpoint URL
api_url = "https://json.astrologyapi.com/v1/astro_details"

# Request data
data = {
        "day": 11,
        "month": 3,
        "year": 1996,
        "hour": 00,
        "min": 58,
        "lat": 23.3441,
        "lon": 85.3096,
        "tzone": 5.5
    }

headers = {
    'x-astrologyapi-key': api_key,
    'Content-Type': 'application/json'
    # Add 'Accept-Language': '<language_code>' if needed
}

try:
    response = requests.post(api_url, headers=headers, json=data)
    response.raise_for_status()  # Raise an exception for bad status codes (4xx or 5xx)

    # Process the response
    response_data = response.json()
    print(json.dumps(response_data, indent=4))

except requests.exceptions.RequestException as e:
    print(f"Error making API request: {e}")
    if hasattr(e, 'response') and e.response is not None:
        try:
            print(f"Error response: {e.response.json()}")
        except json.JSONDecodeError:
             print(f"Error response (non-JSON): {e.response.text}")
