from cryptography.fernet import Fernet, InvalidToken
from flask import current_app, has_app_context
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator


class EncryptedText(TypeDecorator):
    """Transparent Fernet encryption for selected text columns."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if not has_app_context():
            raise RuntimeError("Encrypted fields can only be used within an application context.")
        key = current_app.config["_FERNET_KEY_BYTES"]
        return Fernet(key).encrypt(str(value).encode("utf-8")).decode("ascii")

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if not has_app_context():
            raise RuntimeError("Encrypted fields can only be used within an application context.")
        key = current_app.config["_FERNET_KEY_BYTES"]
        try:
            return Fernet(key).decrypt(value.encode("ascii")).decode("utf-8")
        except (InvalidToken, UnicodeError) as exc:
            raise ValueError("Encrypted database field could not be decrypted; verify FERNET_KEY.") from exc
