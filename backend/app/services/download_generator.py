"""
Download file generator — creates CSV and XLSX files from verification results.

Exports:
  - Clean: valid emails (+ optionally unknown/risky if keep_unknown=True)
  - Excluded: invalid, duplicate, disposable (+ unknown/risky if keep_unknown=False)
  - All: every email with status and reason
"""
import io
import logging
from typing import List, Dict, Any

import pandas as pd

from app.services.verifier.classifier import EmailStatus

logger = logging.getLogger(__name__)


def _build_dataframe(results: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Convert results list to a pandas DataFrame.
    
    Each result has: email, status, reason, row_number
    """
    if not results:
        return pd.DataFrame(columns=["email", "status", "reason"])
    
    return pd.DataFrame(results)


def generate_clean_csv(results: List[Dict[str, Any]], keep_unknown: bool = True) -> bytes:
    """
    Generate a CSV file containing only "clean" emails.
    
    Clean = valid + (unknown + risky if keep_unknown=True).
    
    Returns raw CSV bytes.
    """
    clean_statuses = {EmailStatus.VALID}
    if keep_unknown:
        clean_statuses.add(EmailStatus.UNKNOWN)
        clean_statuses.add(EmailStatus.RISKY)
    
    clean_results = [r for r in results if r["status"] in clean_statuses]
    df = _build_dataframe(clean_results)
    
    # Export only email column for clean CSV
    if not df.empty:
        df = df[["email"]]
    
    return df.to_csv(index=False).encode('utf-8')


def generate_excluded_csv(results: List[Dict[str, Any]], keep_unknown: bool = True) -> bytes:
    """
    Generate a CSV file containing "excluded" emails.
    
    Excluded = invalid + duplicate + disposable + (unknown + risky if keep_unknown=False).
    
    Includes status and reason columns for transparency.
    """
    excluded_statuses = {EmailStatus.INVALID, EmailStatus.DUPLICATE, EmailStatus.DISPOSABLE}
    if not keep_unknown:
        excluded_statuses.add(EmailStatus.UNKNOWN)
        excluded_statuses.add(EmailStatus.RISKY)
    
    excluded_results = [r for r in results if r["status"] in excluded_statuses]
    df = _build_dataframe(excluded_results)
    
    # Include email, status, reason
    if not df.empty:
        df = df[["email", "status", "reason"]]
    
    return df.to_csv(index=False).encode('utf-8')


def generate_all_csv(results: List[Dict[str, Any]]) -> bytes:
    """
    Generate a CSV file containing all emails with their verification status.
    
    Columns: email, status, reason
    """
    df = _build_dataframe(results)
    
    if not df.empty:
        df = df[["email", "status", "reason"]]
    
    return df.to_csv(index=False).encode('utf-8')


def generate_clean_xlsx(results: List[Dict[str, Any]], keep_unknown: bool = True) -> bytes:
    """
    Generate an XLSX file containing only "clean" emails.
    
    Returns raw XLSX bytes.
    """
    clean_statuses = {EmailStatus.VALID}
    if keep_unknown:
        clean_statuses.add(EmailStatus.UNKNOWN)
        clean_statuses.add(EmailStatus.RISKY)
    
    clean_results = [r for r in results if r["status"] in clean_statuses]
    df = _build_dataframe(clean_results)
    
    if not df.empty:
        df = df[["email"]]
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Clean Emails')
    
    return output.getvalue()


def generate_excluded_xlsx(results: List[Dict[str, Any]], keep_unknown: bool = True) -> bytes:
    """
    Generate an XLSX file containing "excluded" emails with status and reason.
    """
    excluded_statuses = {EmailStatus.INVALID, EmailStatus.DUPLICATE, EmailStatus.DISPOSABLE}
    if not keep_unknown:
        excluded_statuses.add(EmailStatus.UNKNOWN)
        excluded_statuses.add(EmailStatus.RISKY)
    
    excluded_results = [r for r in results if r["status"] in excluded_statuses]
    df = _build_dataframe(excluded_results)
    
    if not df.empty:
        df = df[["email", "status", "reason"]]
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Excluded Emails')
    
    return output.getvalue()


def generate_all_xlsx(results: List[Dict[str, Any]]) -> bytes:
    """
    Generate an XLSX file containing all emails with status and reason.
    """
    df = _build_dataframe(results)
    
    if not df.empty:
        df = df[["email", "status", "reason"]]
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='All Results')
    
    return output.getvalue()
