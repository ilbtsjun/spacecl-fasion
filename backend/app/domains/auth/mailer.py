import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import get_settings
from app.core.masking import mask_email

settings = get_settings()
logger = logging.getLogger(__name__)


def send_reset_mail(to: str, code: str) -> None:
    if not settings.MAIL_USERNAME:
        logger.warning("비밀번호 재설정 인증번호 %s: %s", mask_email(to), code)
        return

    message = EmailMessage()
    message["Subject"] = "[CoDI] 비밀번호 재설정 인증번호"
    message["From"] = settings.MAIL_USERNAME
    message["To"] = to
    message.set_content(
        f"인증번호: {code}\n\n10분 안에 입력해 주세요.\n"
        "직접 요청하지 않았다면 이 메일을 무시하셔도 됩니다."
    )
    try:
        with smtplib.SMTP(settings.MAIL_HOST, settings.MAIL_PORT, timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("비밀번호 재설정 메일 발송 실패")
