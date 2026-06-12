"""Test data for checkpoint tests."""
import openpyxl
from pathlib import Path

def create_test_excel(path: Path, rows: int = 5) -> None:
    """Create a test Excel with proper headers for testing."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Erkeztetes"

    # Headers
    headers = ["Azonosito", "Mod", "Szervezet", "Cimzett", "Targy", "Statusz", "Iktato"]
    for col, header in enumerate(headers, 1):
        ws.cell(1, col, header)

    # Sample data
    for r in range(2, rows + 2):
        ws.cell(r, 1, f"TEST-{r-1:03d}")
        ws.cell(r, 2, "email")
        ws.cell(r, 3, "Test Org")
        ws.cell(r, 4, "Test User")
        ws.cell(r, 5, f"Test subject {r}")

    wb.save(path)
