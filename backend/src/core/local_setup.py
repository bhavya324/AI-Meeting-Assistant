"""Development-only setup needed by a fresh local installation."""

from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from src.core.config import Settings


def ensure_local_jwt_keys(settings: Settings) -> None:
    """Create a persistent development key pair when a fresh clone has none."""
    private_path = Path(settings.jwt_private_key_path)
    public_path = Path(settings.jwt_public_key_path)

    if private_path.is_file() and public_path.is_file():
        return
    if settings.app_env != "development":
        raise RuntimeError(
            "JWT keys are missing. Configure JWT_PRIVATE_KEY_PATH and "
            "JWT_PUBLIC_KEY_PATH before starting a non-development environment."
        )

    private_path.parent.mkdir(parents=True, exist_ok=True)
    public_path.parent.mkdir(parents=True, exist_ok=True)

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    public_path.write_bytes(
        private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
