
import urllib.parse
import webbrowser

# Dummy UK mobile number
customer_phone = "447548433517"

message = (
    "Hello! This is Burkin Auto. "
    "Your vehicle estimate is ready. "
    "Thank you for choosing Burkin Auto!"
)

encoded_message = urllib.parse.quote(message)

url = (
    f"https://web.whatsapp.com/send"
    f"?phone={customer_phone}"
    f"&text={encoded_message}"
)

webbrowser.open(url)

print("WhatsApp opened. Click Send manually.")