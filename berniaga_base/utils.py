import re
import secrets
import string


def slugify_db_name(value, prefix="berniaga"):
    value = (value or "").strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    if not value:
        value = prefix
    if not value.startswith(prefix):
        value = f"{prefix}_{value}"
    return value[:63]


def generate_password(length=12):
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))

