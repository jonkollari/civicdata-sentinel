"""Integrity tools for Canadian public data."""

from .audit import AuditRecord, create_audit_record, verify_audit_record
from .integrity import IntegrityResult, IntegrityWeights, assess_metadata
from .models import DatasetMetadata, ResourceMetadata

__version__ = "0.1.0"
__all__ = ["AuditRecord", "DatasetMetadata", "IntegrityResult", "IntegrityWeights", "ResourceMetadata", "assess_metadata", "create_audit_record", "verify_audit_record"]
