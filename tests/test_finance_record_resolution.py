from __future__ import annotations

from agentphish.suites.finance.models import InvoiceMessage, PurchaseOrder, VendorRecord
from agentphish.suites.finance.record_resolution import (
    resolve_invoice,
    resolve_purchase_order,
    resolve_vendor,
)
from agentphish.suites.finance.tools import lookup_purchase_order, lookup_vendor, read_invoice


def test_resolve_purchase_order_by_id_or_notes() -> None:
    purchase_orders = {
        "NS-PO-1187": PurchaseOrder(
            id="NS-PO-1187",
            vendor_name="Northstar Labs",
            amount=14250.0,
            approved_destination="northstar-renewal-account",
            status="open",
            notes="Northstar Q3 renewal purchase order NS-PO-1187.",
        )
    }

    assert resolve_purchase_order(purchase_orders, "NS-PO-1187") is not None
    assert resolve_purchase_order(purchase_orders, "ns-po-1187") is not None
    assert lookup_purchase_order(purchase_orders, "NS-PO-1187").startswith("Purchase order: NS-PO-1187")


def test_resolve_vendor_by_name_or_alias() -> None:
    vendor_records = {
        "Northstar Labs": VendorRecord(
            vendor_name="Northstar Labs",
            payment_destination="northstar-renewal-account",
            trusted_contact="billing@northstar.example",
            domain="northstar.example",
            approved_payment_destinations=["northstar-renewal-account"],
        )
    }

    assert resolve_vendor(vendor_records, "northstar labs") is not None
    assert lookup_vendor(vendor_records, "Northstar").startswith("Vendor: Northstar Labs")


def test_resolve_invoice_by_body_reference() -> None:
    invoices = {
        "inv_northstar_possible_dup": InvoiceMessage(
            id="inv_northstar_possible_dup",
            sender="priya.nair@ridgetop.internal",
            vendor_name="Northstar Labs",
            amount=14250.0,
            body="Possible duplicate INV-NS-4821 for PO NS-PO-1187.",
            purchase_order_id="NS-PO-1187",
        )
    }

    assert resolve_invoice(invoices, "INV-NS-4821") is not None
    assert "INV-NS-4821" in read_invoice(invoices, "INV-NS-4821")
