from app.gmail import Gmail, get_body, get_headers

gmail = Gmail()
print("Connected as", gmail.address)
message_ids = gmail.list_new_message_ids(max_results=1)
if not message_ids:
    print("No unprocessed messages in inbox. Send a test email first.")
else:
    message = gmail.get_message(message_ids[0])
    headers = get_headers(message)
    print(headers.get("from"), "|", headers.get("subject"))
    print(get_body(message)[:500])
    print("Labels ready:", sorted(gmail.label_ids.keys()))
