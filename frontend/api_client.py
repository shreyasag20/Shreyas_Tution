"""HTTP client for communicating exclusively with the FastAPI backend."""

from __future__ import annotations

import os
from typing import Any

import requests

DEFAULT_API_URL = os.getenv("TUITION_API_URL", "http://127.0.0.1:8000")
REQUEST_TIMEOUT = 10


class APIClientError(Exception):
    """Raised when the FastAPI backend returns an error or is unreachable."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class TuitionAPIClient:
    """Thin, stateless HTTP client for the Tuition Class Enrollment Manager API."""

    def __init__(self, base_url: str = DEFAULT_API_URL) -> None:
        self.base_url = base_url.rstrip("/")

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        cleaned_params = (
            {k: v for k, v in params.items() if v is not None and v != ""}
            if params
            else None
        )
        try:
            response = requests.request(
                method=method,
                url=url,
                params=cleaned_params,
                json=json,
                timeout=REQUEST_TIMEOUT,
            )
        except requests.ConnectionError as exc:
            raise APIClientError(
                f"Cannot connect to FastAPI backend at {self.base_url}. "
                "Ensure the backend server is running."
            ) from exc
        except requests.Timeout as exc:
            raise APIClientError(
                f"Request to {url} timed out after {REQUEST_TIMEOUT}s."
            ) from exc
        except requests.RequestException as exc:
            raise APIClientError(f"HTTP request failed: {exc}") from exc

        if response.status_code >= 400:
            detail = self._extract_error_detail(response)
            raise APIClientError(detail, status_code=response.status_code)

        if not response.content:
            return None
        return response.json()

    @staticmethod
    def _extract_error_detail(response: requests.Response) -> str:
        try:
            data = response.json()
        except ValueError:
            return f"HTTP {response.status_code}: {response.text or 'Unknown error'}"

        detail = data.get("detail")
        if isinstance(detail, str):
            return detail
        if isinstance(detail, list):
            messages = []
            for err in detail:
                loc = " -> ".join(str(part) for part in err.get("loc", []) if part != "body")
                msg = err.get("msg", "Invalid value")
                messages.append(f"{loc}: {msg}" if loc else msg)
            return "; ".join(messages)
        return f"HTTP {response.status_code}: {data}"

    # Health
    def health_check(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    # Dashboard & Reports
    def get_dashboard_stats(self) -> dict[str, Any]:
        return self._request("GET", "/dashboard/stats")

    def get_reports(
        self,
        *,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            "/reports",
            params={"start_date": start_date, "end_date": end_date},
        )

    # Batches
    def list_batches(self) -> list[dict[str, Any]]:
        return self._request("GET", "/batches")

    def create_batch(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/batches", json=payload)

    def update_batch(self, batch_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/batches/{batch_id}", json=payload)

    def delete_batch(self, batch_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/batches/{batch_id}")

    # Enrollments
    def list_enrollments(
        self,
        *,
        search: str | None = None,
        subject: str | None = None,
        batch_id: int | None = None,
        status: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        sort_by: str = "id",
        sort_order: str = "desc",
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/enrollments",
            params={
                "search": search,
                "subject": subject,
                "batch_id": batch_id,
                "status": status,
                "start_date": start_date,
                "end_date": end_date,
                "sort_by": sort_by,
                "sort_order": sort_order,
            },
        )

    def export_enrollments_csv(
        self,
        *,
        search: str | None = None,
        subject: str | None = None,
        batch_id: int | None = None,
        status: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        sort_by: str = "id",
        sort_order: str = "desc",
    ) -> bytes:
        url = f"{self.base_url}/enrollments/export/csv"
        params = {
            k: v
            for k, v in {
                "search": search,
                "subject": subject,
                "batch_id": batch_id,
                "status": status,
                "start_date": start_date,
                "end_date": end_date,
                "sort_by": sort_by,
                "sort_order": sort_order,
            }.items()
            if v is not None and v != ""
        }
        try:
            response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
        except requests.RequestException as exc:
            raise APIClientError(f"CSV export failed: {exc}") from exc
        if response.status_code >= 400:
            raise APIClientError(
                self._extract_error_detail(response), status_code=response.status_code
            )
        return response.content

    def get_enrollment(self, enrollment_id: int) -> dict[str, Any]:
        return self._request("GET", f"/enrollments/{enrollment_id}")

    def create_enrollment(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/enrollments", json=payload)

    def update_enrollment(
        self, enrollment_id: int, payload: dict[str, Any]
    ) -> dict[str, Any]:
        return self._request("PUT", f"/enrollments/{enrollment_id}", json=payload)

    def update_enrollment_status(
        self, enrollment_id: int, status: str
    ) -> dict[str, Any]:
        return self._request(
            "PATCH", f"/enrollments/{enrollment_id}/status", json={"status": status}
        )

    def delete_enrollment(self, enrollment_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/enrollments/{enrollment_id}")

    # Fee Payments
    def list_payments(
        self,
        *,
        enrollment_id: int | None = None,
        payment_status: str | None = None,
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/payments",
            params={
                "enrollment_id": enrollment_id,
                "payment_status": payment_status,
            },
        )

    def create_payment(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/payments", json=payload)

    def update_payment(
        self, payment_id: int, payload: dict[str, Any]
    ) -> dict[str, Any]:
        return self._request("PUT", f"/payments/{payment_id}", json=payload)

    def delete_payment(self, payment_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/payments/{payment_id}")
