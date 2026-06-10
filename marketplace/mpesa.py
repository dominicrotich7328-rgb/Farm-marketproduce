import requests
import base64
from datetime import datetime
from django.conf import settings
import json

def get_access_token():
    consumer_key = settings.MPESA_CONSUMER_KEY
    consumer_secret = settings.MPESA_CONSUMER_SECRET
    api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    
    r = requests.get(api_url, auth=(consumer_key, consumer_secret))
    
    
    if r.status_code != 200:
        print("Token Error:", r.status_code, r.text)
        return None
        
    try:
        return r.json()['access_token']
    except (KeyError, json.JSONDecodeError):
        print("Token JSON Error:", r.text)
        return None

def lipa_na_mpesa(phone_number, amount, order_id):
    access_token = get_access_token()
    if not access_token:
        return {"ResponseCode": "1", "error": "Failed to get access token. Check Daraja keys."}
    
    api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password = base64.b64encode(
        (settings.MPESA_SHORTCODE + settings.MPESA_PASSKEY + timestamp).encode()
    ).decode()

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"  
    }
    
    payload = {
        "BusinessShortCode": settings.MPESA_SHORTCODE,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": settings.MPESA_SHORTCODE,
        "PhoneNumber": phone_number,
        "CallBackURL": settings.MPESA_CALLBACK_URL,
        "AccountReference": f"Order{order_id}",
        "TransactionDesc": "Payment for Farm Produce"
    }

    response = requests.post(api_url, json=payload, headers=headers)
    
   
    try:
        data = response.json()
        print("STK Response:", data)
        return data
    except json.JSONDecodeError:
        print("STK Raw Response:", response.status_code, response.text)
        return {"ResponseCode": "1", "error": "Invalid response from M-Pesa"}