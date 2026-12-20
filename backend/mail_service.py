import asyncio
import html
import logging
import smtplib
from email.message import EmailMessage

from .config import settings

log = logging.getLogger("agrilens")


def _wrap_template(*, title: str, preheader: str, heading: str, name: str,
                   body_html: str, signoff_lead: str, email: str, footer_note: str) -> str:
    safe_name = html.escape(name or "there")
    safe_email = html.escape(email)
    return f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="x-apple-disable-message-reformatting">
<meta name="color-scheme" content="light dark">
<meta name="supported-color-schemes" content="light dark">
<title>{html.escape(title)}</title>
<style type="text/css">
  html, body {{ margin: 0 !important; padding: 0 !important; width: 100% !important; height: 100% !important; -webkit-text-size-adjust: 100%; -ms-text-size-adjust: 100%; }}
  table, td {{ border-collapse: collapse; mso-table-lspace: 0pt; mso-table-rspace: 0pt; }}
  @media only screen and (max-width: 960px) {{
    .bg, .card  {{ width: 100% !important; max-width: 100% !important; min-width: 100% !important; background-color: #ffffff !important; }}
    .outer-pad  {{ padding: 0 !important; vertical-align: top !important; }}
    .pad        {{ padding-left: 18px !important; padding-right: 18px !important; }}
    .pad-logo   {{ padding: 24px 18px 18px 18px !important; }}
    .pad-title  {{ padding: 16px 18px 18px 18px !important; font-size: 26px !important; line-height: 34px !important; }}
    .pad-close  {{ padding: 2px 18px 28px 18px !important; }}
    .pad-ftr    {{ padding: 18px 18px 24px 18px !important; }}
    .callout    {{ padding: 18px 18px !important; }}
    .otp-code   {{ font-size: 32px !important; line-height: 40px !important; letter-spacing: 6px !important; }}
  }}
</style>
<style type="text/css">
  :root {{ color-scheme: light dark; supported-color-schemes: light dark; }}

  /* ---------- Dark mode (follows the user's device / app setting) ---------- */
  @media (prefers-color-scheme: dark) {{
    .bg          {{ background-color: #121512 !important; }}
    .card        {{ background-color: #1b201b !important; }}
    .t-title     {{ color: #f1f3f1 !important; border-bottom-color: #2f3a30 !important; }}
    .t-body      {{ color: #c9d0c9 !important; }}
    .t-head      {{ color: #8fd694 !important; }}
    .t-strong    {{ color: #f1f3f1 !important; }}
    .t-muted     {{ color: #8d978d !important; }}
    .logo-agri   {{ color: #ffffff !important; }}
    .logo-lens   {{ color: #66bb6a !important; }}
    .platform    {{ color: #7cc383 !important; }}
    .badge       {{ background-color: #2e7d32 !important; }}
    .callout     {{ background-color: #213024 !important; }}
    .callout-bar {{ background-color: #66bb6a !important; }}
    .callout-h   {{ color: #a5e3a9 !important; }}
    .callout-p   {{ color: #b3bdb3 !important; }}
    .check       {{ color: #66bb6a !important; }}
    .footer      {{ background-color: #161a16 !important; border-top-color: #2f3a30 !important; color: #8d978d !important; }}
    .footer a    {{ color: #8d978d !important; }}
    .signoff     {{ color: #8fd694 !important; }}
  }}
  @media only screen and (max-width: 960px) and (prefers-color-scheme: dark) {{
    .bg          {{ background-color: #1b201b !important; }}
  }}
</style>
</head>
<body class="bg" style="margin:0;padding:0;width:100%;background-color:#f4f6f4;">

<!-- Preheader (hidden preview text) -->
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">
  {html.escape(preheader)}
</div>

<table class="bg" role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;background-color:#f4f6f4;">
  <tr>
    <td class="outer-pad" align="center" width="100%" style="width:100%;padding:24px 0;">
      <!--[if (gte mso 9)|(IE)]><table role="presentation" align="center" width="600" cellpadding="0" cellspacing="0" border="0"><tr><td width="600"><![endif]-->
      <table class="card" role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;margin:0 auto;background-color:#ffffff;">

        <!-- Accent strip -->
        <tr>
          <td width="100%" style="width:100%;font-size:0;line-height:0;">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;">
              <tr>
                <td width="70%" height="6" style="width:70%;height:6px;background-color:#4f9d5d;font-size:0;line-height:0;">&nbsp;</td>
                <td width="30%" height="6" style="width:30%;height:6px;background-color:#c4a23a;font-size:0;line-height:0;">&nbsp;</td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- Logo -->
        <tr>
          <td class="pad-logo" style="padding:32px 40px 22px 40px;">
            <table role="presentation" cellpadding="0" cellspacing="0" border="0">
              <tr>
                <td class="badge" width="52" height="52" align="center" valign="middle" style="width:52px;height:52px;background-color:#1f4d2b;border-radius:14px;font-size:26px;line-height:52px;color:#ffffff;">
                  &#127807;
                </td>
                <td style="padding-left:14px;" valign="middle">
                  <div style="font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:28px;line-height:30px;font-weight:800;letter-spacing:-0.5px;">
                    <span class="logo-agri" style="color:#111111;">Agri</span><span class="logo-lens" style="color:#2e7d32;">lens</span>
                  </div>
                  <div class="platform" style="font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:11px;line-height:16px;font-weight:600;letter-spacing:3px;text-transform:uppercase;color:#4f9d5d;">
                    Platform
                  </div>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- Title -->
        <tr>
          <td class="t-title pad-title" style="padding:20px 40px 24px 40px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:30px;line-height:38px;color:#222222;border-bottom:1px solid #d6ead8;">
            {html.escape(heading)}
          </td>
        </tr>

        <!-- Greeting -->
        <tr>
          <td class="t-body pad" style="padding:32px 40px 0 40px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:17px;line-height:26px;color:#444444;">
            Hi {safe_name},
          </td>
        </tr>

        {body_html}

        <tr>
          <td class="t-body pad" style="padding:26px 40px 0 40px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:17px;line-height:26px;color:#444444;">
            {html.escape(signoff_lead)}
          </td>
        </tr>

        <tr>
          <td class="signoff pad" style="padding:6px 40px 0 40px;font-family:Georgia,'Times New Roman',serif;font-size:18px;line-height:26px;color:#1f4d2b;">
            <strong>The Agrilens Team</strong>
          </td>
        </tr>

        <tr>
          <td class="t-muted pad-close" style="padding:2px 40px 36px 40px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:14px;line-height:22px;color:#888888;">
            Building the future of intelligent business.
          </td>
        </tr>

        <!-- Footer -->
        <tr>
          <td class="footer pad-ftr" style="padding:22px 40px 30px 40px;background-color:#f3f9f3;border-top:1px solid #d6ead8;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:12.5px;line-height:20px;color:#999999;">
            This email was sent to <a href="mailto:{safe_email}" style="color:#999999;text-decoration:underline;">{safe_email}</a> {html.escape(footer_note)}
          </td>
        </tr>

      </table>
      <!--[if (gte mso 9)|(IE)]></td></tr></table><![endif]-->
    </td>
  </tr>
</table>

</body>
</html>"""


def welcome_email_html(name: str, email: str, is_new: bool = False) -> str:
    heading = "Welcome to Agrilens" if is_new else "Welcome Back"
    intro = (
        "You've successfully created and verified your Agrilens account. We're glad to have you here."
        if is_new else
        "You've successfully signed in to your Agrilens account. We're glad to have you here."
    )
    footer_note = (
        "because you created your Agrilens account."
        if is_new else
        "because you signed in to your Agrilens account."
    )
    body_html = f"""
        <tr>
          <td class="t-body pad" style="padding:18px 40px 0 40px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:17px;line-height:27px;color:#444444;">
            {html.escape(intro)}
          </td>
        </tr>

        <!-- Callout -->
        <tr>
          <td class="pad" style="padding:28px 40px 0 40px;">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;">
              <tr>
                <td class="callout-bar" width="4" style="width:4px;background-color:#4f9d5d;font-size:0;line-height:0;">&nbsp;</td>
                <td class="callout" style="background-color:#eef7ef;padding:22px 26px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;">
                  <p class="callout-h" style="margin:0 0 10px 0;font-size:17px;line-height:27px;font-weight:bold;color:#1f4d2b;">
                    At Agrilens, we're building the future of intelligent business automation.
                  </p>
                  <p class="callout-p" style="margin:0;font-size:15.5px;line-height:25px;color:#666666;">
                    From AI-powered workflows to real-time decision making &mdash; you now have access to enterprise-grade tools designed to help your business move faster and smarter.
                  </p>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- Features -->
        <tr>
          <td class="t-body pad" style="padding:30px 40px 0 40px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:17px;line-height:26px;color:#444444;">
            Here's what you can do today:
          </td>
        </tr>

        <tr>
          <td class="pad" style="padding:14px 40px 0 40px;">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;">
              <tr>
                <td class="check" width="28" valign="top" style="width:28px;padding:8px 0;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:17px;line-height:26px;color:#4f9d5d;font-weight:bold;">&#10003;</td>
                <td class="t-body" valign="top" style="padding:8px 0;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:16px;line-height:25px;color:#444444;">
                  <strong class="t-head" style="color:#1f4d2b;">Automate Workflows</strong> &mdash; Set up intelligent automation pipelines in minutes.
                </td>
              </tr>
              <tr>
                <td class="check" width="28" valign="top" style="width:28px;padding:8px 0;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:17px;line-height:26px;color:#4f9d5d;font-weight:bold;">&#10003;</td>
                <td class="t-body" valign="top" style="padding:8px 0;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:16px;line-height:25px;color:#444444;">
                  <strong class="t-head" style="color:#1f4d2b;">AI-Powered Insights</strong> &mdash; Get real-time analytics and predictive intelligence.
                </td>
              </tr>
              <tr>
                <td class="check" width="28" valign="top" style="width:28px;padding:8px 0;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:17px;line-height:26px;color:#4f9d5d;font-weight:bold;">&#10003;</td>
                <td class="t-body" valign="top" style="padding:8px 0;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:16px;line-height:25px;color:#444444;">
                  <strong class="t-head" style="color:#1f4d2b;">Scale with Confidence</strong> &mdash; Enterprise-grade security and infrastructure that grows with you.
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- Closing -->
        <tr>
          <td class="t-body pad" style="padding:26px 40px 0 40px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:17px;line-height:27px;color:#444444;">
            You're now part of a growing community of businesses that are choosing intelligence over complexity. We're excited to have you on this journey.
          </td>
        </tr>"""
    return _wrap_template(
        title="Welcome to Agrilens" if is_new else "Welcome Back to Agrilens",
        preheader=intro,
        heading=heading,
        name=name,
        body_html=body_html,
        signoff_lead="Welcome aboard,",
        email=email,
        footer_note=footer_note,
    )


def otp_email_html(name: str, email: str, otp: str, purpose: str = "verify") -> str:
    is_reset = purpose == "reset"
    heading = "Reset Your Password" if is_reset else "Verify Your Email"
    intro = (
        "We received a request to reset your Agrilens account password. Use the verification code below to continue:"
        if is_reset else
        "Use the verification code below to complete your Agrilens registration and verify your email address:"
    )
    footer_note = (
        "because a password reset was requested for your Agrilens account."
        if is_reset else
        "to verify your new Agrilens account."
    )
    body_html = f"""
        <tr>
          <td class="t-body pad" style="padding:18px 40px 0 40px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:17px;line-height:27px;color:#444444;">
            {html.escape(intro)}
          </td>
        </tr>

        <!-- OTP Callout -->
        <tr>
          <td class="pad" style="padding:28px 40px 0 40px;">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;">
              <tr>
                <td class="callout-bar" width="4" style="width:4px;background-color:#4f9d5d;font-size:0;line-height:0;">&nbsp;</td>
                <td class="callout" style="background-color:#eef7ef;padding:24px 26px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;">
                  <p class="callout-h" style="margin:0 0 8px 0;font-size:13px;line-height:18px;font-weight:bold;letter-spacing:1.5px;text-transform:uppercase;color:#1f4d2b;">
                    One-Time Verification Code
                  </p>
                  <p class="t-strong otp-code" style="margin:0;font-family:'Courier New',Courier,monospace;font-size:36px;line-height:44px;font-weight:800;letter-spacing:8px;color:#111111;">
                    {html.escape(otp)}
                  </p>
                  <p class="callout-p" style="margin:10px 0 0 0;font-size:14.5px;line-height:22px;color:#666666;">
                    This code expires in <strong class="t-head" style="color:#1f4d2b;">10 minutes</strong>. Do not share it with anyone.
                  </p>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <tr>
          <td class="t-body pad" style="padding:26px 40px 0 40px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:16px;line-height:26px;color:#444444;">
            If you didn't request this code, you can safely ignore this email &mdash; your Agrilens account remains secure.
          </td>
        </tr>"""
    return _wrap_template(
        title=f"{heading} - Agrilens",
        preheader=f"Your Agrilens verification code is {otp}",
        heading=heading,
        name=name,
        body_html=body_html,
        signoff_lead="Regards,",
        email=email,
        footer_note=footer_note,
    )


def _send_sync(to_email: str, subject: str, html_body: str, text_body: str):
    if not settings.mail_username or not settings.mail_password:
        raise RuntimeError("MAIL_USERNAME / MAIL_PASSWORD not set in .env")
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"Agrilens Platform <{settings.mail_username}>"
    msg["To"] = to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")
    with smtplib.SMTP(settings.mail_host, settings.mail_port, timeout=20) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.login(settings.mail_username, settings.mail_password)
        smtp.send_message(msg)


async def send_welcome_email(name: str, email: str, is_new: bool = False):
    subj = "Welcome to Agrilens" if is_new else "Welcome Back to Agrilens"
    html_body = welcome_email_html(name, email, is_new=is_new)
    txt_body = f"Hi {name},\n\nYou've successfully signed in to your Agrilens account.\n\nThe Agrilens Team"
    try:
        await asyncio.to_thread(_send_sync, email, subj, html_body, txt_body)
    except Exception as e:
        log.warning("Failed to send welcome email to %s: %s", email, str(e)[:200])


async def send_otp_email(name: str, email: str, otp: str, purpose: str = "verify"):
    subj = "Reset your Agrilens password" if purpose == "reset" else "Verify your Agrilens account"
    html_body = otp_email_html(name, email, otp, purpose=purpose)
    txt_body = f"Hi {name},\n\nYour Agrilens verification code is: {otp}\nThis code expires in 10 minutes.\n\nThe Agrilens Team"
    await asyncio.to_thread(_send_sync, email, subj, html_body, txt_body)
