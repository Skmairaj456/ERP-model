"""
PP ERP — Shared domain enums.
Used across Finance, CRM, Inventory, HR for unified semantics.
"""
from enum import Enum


class PartyType(str, Enum):
    ORGANIZATION = "organization"
    PERSON = "person"


class PartyRole(str, Enum):
    CUSTOMER = "customer"
    VENDOR = "vendor"
    EMPLOYEE = "employee"
    CONTACT = "contact"


class TransactionType(str, Enum):
    QUOTE = "quote"
    ORDER = "order"
    INVOICE = "invoice"
    BILL = "bill"
    PAYMENT = "payment"
    JOURNAL = "journal"
    ADJUSTMENT = "adjustment"
    CREDIT_NOTE = "credit_note"
    DEBIT_NOTE = "debit_note"


class TransactionStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class LineType(str, Enum):
    ITEM = "item"
    TAX = "tax"
    DISCOUNT = "discount"
    SHIPPING = "shipping"
    OTHER = "other"


class ProductType(str, Enum):
    GOODS = "goods"
    SERVICE = "service"


class StockMovementType(str, Enum):
    IN = "in"
    OUT = "out"
    TRANSFER = "transfer"
    ADJUSTMENT = "adjustment"


# CRM
class LeadStatus(str, Enum):
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    CONVERTED = "converted"
    LOST = "lost"


class LeadSource(str, Enum):
    WEBSITE = "website"
    REFERRAL = "referral"
    CAMPAIGN = "campaign"
    OTHER = "other"


class ActivityType(str, Enum):
    TASK = "task"
    CALL = "call"
    EMAIL = "email"
    MEETING = "meeting"
    OTHER = "other"


# Finance
class AccountType(str, Enum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    INCOME = "income"
    EXPENSE = "expense"
