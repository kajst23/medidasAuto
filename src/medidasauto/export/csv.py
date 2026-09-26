"""CSV export: a simpler, spreadsheet-agnostic alternative to the Excel workbook.

Shares column definitions with ``export/excel.py`` so both exports always
agree on what a "column" means for a given profile.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pandas as pd

from medidasauto.domain.models import ProductionRow
from medidasauto.domain.profiles import CompanyProfile
from medidasauto.export.excel import production_rows_to_table


def generate_csv_filename(now: datetime | None = None) -> str:
    """CSV filename, matching the Excel naming convention."""
    momento = now or datetime.now(UTC)
    return f"pedidos_{momento:%Y-%m-%d_%H%M}.csv"


def export_to_csv_bytes(rows: list[ProductionRow], profile: CompanyProfile) -> bytes:
    """Build the production table as UTF-8 CSV bytes (with BOM, for Excel on Windows)."""
    tabla = production_rows_to_table(rows, profile)
    df = pd.DataFrame(tabla, columns=list(profile.columnas_excel))
    return df.to_csv(index=False).encode("utf-8-sig")
