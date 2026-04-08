import smtplib, os

sender = os.getenv('SENDER_EMAIL', '')
pwd    = os.getenv('SENDER_APP_PASSWORD', '')

print(f"Sender loaded: {sender}")
print(f"Password loaded: {'YES (' + str(len(pwd)) + ' chars)' if pwd else 'NO'}")

try:
    with smtplib.SMTP('smtp.gmail.com', 587) as s:
        s.ehlo()
        s.starttls()
        s.login(sender, pwd)
        print("SMTP LOGIN: SUCCESS ✅")
except Exception as e:
    print(f"SMTP LOGIN: FAILED ❌ — {e}")
