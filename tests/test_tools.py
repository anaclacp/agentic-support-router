"""Tests for mock tool functions — no Groq API required."""

import pytest

from app.tools.billing_tools import get_customer_plan, get_invoice, get_payment_methods
from app.tools.cancellation_tools import (
    get_cancellation_policy,
    get_retention_offers,
    process_cancellation,
)
from app.tools.sales_tools import compare_plans, get_available_plans, get_promotions
from app.tools.technical_tools import (
    check_service_status,
    get_error_details,
    get_known_issues,
)


# ---------------------------------------------------------------------------
# Billing tools
# ---------------------------------------------------------------------------


class TestGetCustomerPlan:
    """Tests for get_customer_plan."""

    @pytest.mark.asyncio
    async def test_known_customer_returns_plan(self) -> None:
        """A recognised customer ID returns their plan details."""
        result = await get_customer_plan("C001")
        assert result["plan"] == "Pro"
        assert result["price"] == 49.90
        assert result["status"] == "active"

    @pytest.mark.asyncio
    async def test_enterprise_customer(self) -> None:
        """C003 is on the Enterprise plan with yearly billing."""
        result = await get_customer_plan("C003")
        assert result["plan"] == "Enterprise"
        assert result["billing_cycle"] == "yearly"

    @pytest.mark.asyncio
    async def test_unknown_customer_returns_error(self) -> None:
        """An unknown customer ID returns an error dict."""
        result = await get_customer_plan("UNKNOWN")
        assert "error" in result
        assert result["error"] == "Customer not found"


class TestGetInvoice:
    """Tests for get_invoice."""

    @pytest.mark.asyncio
    async def test_paid_invoice(self) -> None:
        """INV-2024-001 is a paid invoice for C001."""
        result = await get_invoice("INV-2024-001")
        assert result["status"] == "paid"
        assert result["customer_id"] == "C001"

    @pytest.mark.asyncio
    async def test_overdue_invoice(self) -> None:
        """INV-2024-002 is overdue."""
        result = await get_invoice("INV-2024-002")
        assert result["status"] == "overdue"

    @pytest.mark.asyncio
    async def test_pending_invoice(self) -> None:
        """INV-2024-003 is pending for C002."""
        result = await get_invoice("INV-2024-003")
        assert result["status"] == "pending"
        assert result["customer_id"] == "C002"

    @pytest.mark.asyncio
    async def test_unknown_invoice_returns_error(self) -> None:
        """An unknown invoice ID returns an error dict."""
        result = await get_invoice("INV-9999")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_invoice_amount(self) -> None:
        """Invoice amounts are returned correctly."""
        result = await get_invoice("INV-2024-001")
        assert result["amount"] == 49.90


class TestGetPaymentMethods:
    """Tests for get_payment_methods."""

    @pytest.mark.asyncio
    async def test_c001_has_two_methods(self) -> None:
        """C001 has a Visa credit card and PIX."""
        result = await get_payment_methods("C001")
        assert len(result["methods"]) == 2
        types = {m["type"] for m in result["methods"]}
        assert "credit_card" in types
        assert "pix" in types

    @pytest.mark.asyncio
    async def test_c002_has_expired_card(self) -> None:
        """C002 has an expired Mastercard."""
        result = await get_payment_methods("C002")
        assert result["methods"][0]["status"] == "expired"

    @pytest.mark.asyncio
    async def test_unknown_customer_returns_error(self) -> None:
        """Unknown customer returns error dict."""
        result = await get_payment_methods("ZZZZ")
        assert "error" in result


# ---------------------------------------------------------------------------
# Technical tools
# ---------------------------------------------------------------------------


class TestCheckServiceStatus:
    """Tests for check_service_status."""

    @pytest.mark.asyncio
    async def test_api_is_operational(self) -> None:
        """The api service should be operational."""
        result = await check_service_status("api")
        assert result["status"] == "operational"

    @pytest.mark.asyncio
    async def test_integrations_has_outage(self) -> None:
        """The integrations service has an outage."""
        result = await check_service_status("integrations")
        assert result["status"] == "outage"

    @pytest.mark.asyncio
    async def test_dashboard_is_degraded(self) -> None:
        """The dashboard is degraded."""
        result = await check_service_status("dashboard")
        assert result["status"] == "degraded"

    @pytest.mark.asyncio
    async def test_case_insensitive_lookup(self) -> None:
        """Service name lookup should be case-insensitive."""
        result = await check_service_status("API")
        assert result["status"] == "operational"

    @pytest.mark.asyncio
    async def test_unknown_service_returns_error(self) -> None:
        """An unknown service name returns an error dict."""
        result = await check_service_status("nonexistent_service")
        assert "error" in result


class TestGetKnownIssues:
    """Tests for get_known_issues."""

    @pytest.mark.asyncio
    async def test_integrations_has_issues(self) -> None:
        """The integrations category has multiple known issues."""
        result = await get_known_issues("integrations")
        assert result["total"] > 0
        assert len(result["issues"]) == result["total"]

    @pytest.mark.asyncio
    async def test_unknown_category_returns_empty(self) -> None:
        """An unrecognised category returns zero issues (not an error)."""
        result = await get_known_issues("nonexistent_category")
        assert result["total"] == 0
        assert result["issues"] == []

    @pytest.mark.asyncio
    async def test_mobile_issues_have_required_fields(self) -> None:
        """Each issue should contain id, title, severity and status."""
        result = await get_known_issues("mobile")
        for issue in result["issues"]:
            assert "id" in issue
            assert "title" in issue
            assert "severity" in issue
            assert "status" in issue


class TestGetErrorDetails:
    """Tests for get_error_details."""

    @pytest.mark.asyncio
    async def test_sync_error_details(self) -> None:
        """ERR_SYNC_001 returns full details including resolution steps."""
        result = await get_error_details("ERR_SYNC_001")
        assert result["code"] == "ERR_SYNC_001"
        assert "resolution_steps" in result
        assert len(result["resolution_steps"]) > 0

    @pytest.mark.asyncio
    async def test_auth_error_details(self) -> None:
        """ERR_AUTH_403 returns an access-forbidden description."""
        result = await get_error_details("ERR_AUTH_403")
        assert "forbidden" in result["title"].lower()

    @pytest.mark.asyncio
    async def test_case_insensitive_code_lookup(self) -> None:
        """Error code lookup should be case-insensitive."""
        result = await get_error_details("err_sync_001")
        assert result["code"] == "ERR_SYNC_001"

    @pytest.mark.asyncio
    async def test_unknown_code_returns_error(self) -> None:
        """An unknown error code returns an error dict."""
        result = await get_error_details("ERR_FAKE_999")
        assert "error" in result


# ---------------------------------------------------------------------------
# Sales tools
# ---------------------------------------------------------------------------


class TestGetAvailablePlans:
    """Tests for get_available_plans."""

    @pytest.mark.asyncio
    async def test_returns_three_plans(self) -> None:
        """There should be exactly three plans: Starter, Pro, Enterprise."""
        result = await get_available_plans()
        assert len(result["plans"]) == 3
        names = {p["name"] for p in result["plans"]}
        assert names == {"Starter", "Pro", "Enterprise"}

    @pytest.mark.asyncio
    async def test_plans_have_required_fields(self) -> None:
        """Each plan should include monthly_price and features."""
        result = await get_available_plans()
        for plan in result["plans"]:
            assert "monthly_price" in plan
            assert "features" in plan
            assert len(plan["features"]) > 0


class TestGetPromotions:
    """Tests for get_promotions."""

    @pytest.mark.asyncio
    async def test_all_promotions_returned_without_filter(self) -> None:
        """Calling without a plan_type returns all promotions."""
        result = await get_promotions()
        assert len(result["promotions"]) > 0

    @pytest.mark.asyncio
    async def test_filter_by_pro(self) -> None:
        """Filtering by 'pro' returns only promotions applicable to Pro."""
        result = await get_promotions(plan_type="pro")
        for promo in result["promotions"]:
            assert "pro" in promo["applicable_plans"]

    @pytest.mark.asyncio
    async def test_promotions_have_discount_field(self) -> None:
        """Every promotion should have a discount field."""
        result = await get_promotions()
        for promo in result["promotions"]:
            assert "discount" in promo


class TestComparePlans:
    """Tests for compare_plans."""

    @pytest.mark.asyncio
    async def test_starter_vs_pro(self) -> None:
        """Comparing Starter and Pro should return a comparison list."""
        result = await compare_plans("starter", "pro")
        assert "comparison" in result
        assert len(result["comparison"]) > 0

    @pytest.mark.asyncio
    async def test_unknown_plan_returns_error(self) -> None:
        """Passing an unknown plan name returns an error dict."""
        result = await compare_plans("starter", "ultimate")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_comparison_includes_price_row(self) -> None:
        """The comparison should include a monthly price row."""
        result = await compare_plans("pro", "enterprise")
        features = [row["feature"] for row in result["comparison"]]
        assert "Monthly Price" in features


# ---------------------------------------------------------------------------
# Cancellation tools
# ---------------------------------------------------------------------------


class TestGetRetentionOffers:
    """Tests for get_retention_offers."""

    @pytest.mark.asyncio
    async def test_standard_customer_gets_offers(self) -> None:
        """A standard customer should receive at least one retention offer."""
        result = await get_retention_offers("C001")
        assert result["total_offers"] > 0
        assert len(result["offers"]) == result["total_offers"]

    @pytest.mark.asyncio
    async def test_enterprise_customer_gets_extra_offer(self) -> None:
        """Enterprise customer C003 should receive a free upgrade offer."""
        result = await get_retention_offers("C003")
        offer_types = {o["type"] for o in result["offers"]}
        assert "free_upgrade" in offer_types

    @pytest.mark.asyncio
    async def test_offers_have_required_fields(self) -> None:
        """Each offer should include offer_id, type, title and description."""
        result = await get_retention_offers("C002")
        for offer in result["offers"]:
            assert "offer_id" in offer
            assert "type" in offer
            assert "title" in offer
            assert "description" in offer


class TestGetCancellationPolicy:
    """Tests for get_cancellation_policy."""

    @pytest.mark.asyncio
    async def test_policy_contains_notice_period(self) -> None:
        """The policy should specify a notice period in days."""
        result = await get_cancellation_policy()
        assert result["policy"]["notice_period_days"] == 30

    @pytest.mark.asyncio
    async def test_policy_includes_data_retention(self) -> None:
        """The policy should include data retention information."""
        result = await get_cancellation_policy()
        assert "data_retention" in result["policy"]

    @pytest.mark.asyncio
    async def test_policy_includes_refund_info(self) -> None:
        """The policy should include refund policy details."""
        result = await get_cancellation_policy()
        assert "refund_policy" in result["policy"]


class TestProcessCancellation:
    """Tests for process_cancellation."""

    @pytest.mark.asyncio
    async def test_returns_ticket_id(self) -> None:
        """A cancellation request should return a ticket ID."""
        result = await process_cancellation("C001", "too expensive")
        assert "ticket_id" in result
        assert result["ticket_id"].startswith("CANCEL-")

    @pytest.mark.asyncio
    async def test_records_reason(self) -> None:
        """The stated reason should be recorded in the response."""
        reason = "switching to competitor"
        result = await process_cancellation("C002", reason)
        assert result["reason_recorded"] == reason

    @pytest.mark.asyncio
    async def test_status_is_cancellation_requested(self) -> None:
        """The status field should be 'cancellation_requested'."""
        result = await process_cancellation("C001", "no longer needed")
        assert result["status"] == "cancellation_requested"

    @pytest.mark.asyncio
    async def test_includes_effective_date(self) -> None:
        """The response should include an effective date."""
        result = await process_cancellation("C003", "budget cut")
        assert "effective_date" in result
        assert result["effective_date"] is not None

    @pytest.mark.asyncio
    async def test_unique_ticket_per_call(self) -> None:
        """Two separate cancellation requests should produce different ticket IDs."""
        r1 = await process_cancellation("C001", "reason a")
        r2 = await process_cancellation("C001", "reason b")
        assert r1["ticket_id"] != r2["ticket_id"]
