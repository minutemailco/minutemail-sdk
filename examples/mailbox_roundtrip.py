"""End-to-end example: create a mailbox, wait for mail, read an attachment.

Point MINUTEMAIL_API_KEY and MINUTEMAIL_BASE_URL at your gateway, then:

    python examples/mailbox_roundtrip.py user@example.com
"""

import sys
import time

from minutemail import MinuteMailClient, APIError

POLL_SECONDS = 5
POLL_LIMIT = 60


def main() -> None:
    import os

    client = MinuteMailClient(
        api_key=os.environ["MINUTEMAIL_API_KEY"],
        base_url=os.environ.get("MINUTEMAIL_BASE_URL", "https://api.minutemail.co"),
    )
    sender = sys.argv[1] if len(sys.argv) > 1 else "sender@example.com"

    mailbox = client.create_mailbox(domain="minutemail.co", recoverable=True, tag="sdk-example")
    address = mailbox["address"]
    print(f"Created mailbox: {address}")

    try:
        # Poll until a mail arrives (an SMTP sender must deliver to `address`).
        for _ in range(POLL_LIMIT):
            mails = client.list_mails(mailbox["id"])["items"]
            if mails:
                mail = client.get_mail(mailbox["id"], mails[0]["id"])
                print("From:", mail.get("sender"))
                print("Subject:", mail.get("subject"))
                print("Body preview:", str(mail.get("body"))[:200])

                attachments = client.list_attachments(mailbox["id"], mail["id"])["items"]
                if attachments:
                    att = client.get_attachment(mailbox["id"], mail["id"], attachments[0]["id"])
                    print("Attachment:", attachments[0]["filename"], len(att.get("data", "")), "chars of base64")
                return
            time.sleep(POLL_SECONDS)
        print("No mail arrived within the polling window.")
    except APIError as exc:
        print("Request failed:", exc)
    finally:
        client.delete_mailbox(mailbox["id"])
        print("Mailbox deleted.")


if __name__ == "__main__":
    main()
