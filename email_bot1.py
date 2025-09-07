import streamlit as st
from datetime import datetime
import imaplib
import email
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from transformers import pipeline
from streamlit_autorefresh import st_autorefresh

# -----------------------
# Hugging Face Summarizer
# -----------------------
st.write("Loading summarizer model... ⚡")
summarizer = pipeline("summarization")

def summarize_text(text):
    try:
        summary_list = summarizer(text, max_length=100, min_length=30, do_sample=False)
        return summary_list[0]['summary_text']
    except Exception as e:
        return "No clear summary found."

# -----------------------
# Email Reply Function
# -----------------------
def send_reply(sender, password, to_email, subject, summary):
    reply = MIMEMultipart()
    reply["From"] = sender
    reply["To"] = to_email
    reply["Subject"] = "Re: " + subject
    reply.attach(MIMEText(
        f"Hello,\n\nThank you for your email.\nSummary:\n{summary}\n\nWe will get back to you soon!",
        "plain"
    ))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(sender, password)
        smtp.sendmail(sender, to_email, reply.as_string())

# -----------------------
# Process Emails
# -----------------------
def process_emails(sender, password):
    imap = imaplib.IMAP4_SSL("imap.gmail.com")
    imap.login(sender, password)
    imap.select("INBOX")

    status, messages = imap.search(None, "UNSEEN")
    email_ids = messages[0].split()
    results = []

    for eid in email_ids:
        status, msg_data = imap.fetch(eid, "(RFC822)")
        raw = msg_data[0][1]
        msg = email.message_from_bytes(raw)

        from_email = email.utils.parseaddr(msg["From"])[1]
        subject = msg["Subject"]

        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    body = part.get_payload(decode=True).decode(errors="ignore")
                    break
        else:
            body = msg.get_payload(decode=True).decode(errors="ignore")

        summary = summarize_text(body)
        send_reply(sender, password, from_email, subject, summary)
        imap.store(eid, '+FLAGS', '\\Seen')

        results.append((from_email, subject, summary))

    imap.close()
    imap.logout()
    return results

# -----------------------
# Streamlit UI
# -----------------------
st.title("📧 Email Auto-Responder with Hugging Face Summarizer")

email_user = st.text_input("Enter your Email")
email_pass = st.text_input("Enter your App Password", type="password")
interval = st.number_input("Check interval (seconds)", min_value=30, value=60)

if email_user and email_pass:
    st_autorefresh(interval * 1000)  # Refresh page every 'interval' seconds
    st.write(f"⏳ Last checked at {datetime.now().strftime('%H:%M:%S')}")

    try:
        results = process_emails(email_user, email_pass)
        if results:
            for from_email, subject, summary in results:
                st.write(f"**From:** {from_email}")
                st.write(f"**Subject:** {subject}")
                st.write(f"**Summary:** {summary}")
                st.success("✅ Auto-replied")
        else:
            st.info("No new unread emails.")
    except Exception as e:
        st.error(f"Error: {e}")
