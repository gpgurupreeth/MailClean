# Verification engine package
from app.services.verifier.engine import verify_email
from app.services.verifier.classifier import VerificationResult, EmailStatus

__all__ = ["verify_email", "VerificationResult", "EmailStatus"]
