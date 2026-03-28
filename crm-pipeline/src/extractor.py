"""
CRM Data Extractor using Playwright
Simulates extraction from a web-based CRM table.
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright, Page

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("crm_extractor")

CRM_HTML = """
<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>CRM System</title></head>
<body>
  <table id="crm-table">
    <thead>
      <tr>
        <th>ID</th><th>Vendedor</th><th>Cliente</th>
        <th>Valor</th><th>Status</th><th>Data</th><th>Produto</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>1</td><td>Ana Costa</td><td>Empresa Alpha</td><td>15200.00</td><td>Fechado</td><td>2024-01-15</td><td>ERP Pro</td></tr>
      <tr><td>2</td><td>Bruno Silva</td><td>Tech Solutions</td><td>8750.50</td><td>Em Negociação</td><td>2024-01-18</td><td>CRM Basic</td></tr>
      <tr><td>3</td><td>Carla Mendes</td><td>StartUp Ltda</td><td>22000.00</td><td>Fechado</td><td>2024-01-20</td><td>ERP Enterprise</td></tr>
      <tr><td>4</td><td>Ana Costa</td><td>Indústria Beta</td><td>5500.00</td><td>Perdido</td><td>2024-01-22</td><td>CRM Pro</td></tr>
      <tr><td>5</td><td>Diego Ramos</td><td>Comércio Gama</td><td>31000.00</td><td>Fechado</td><td>2024-01-25</td><td>ERP Enterprise</td></tr>
      <tr><td>6</td><td>Bruno Silva</td><td>Distribuidora XYZ</td><td>12400.00</td><td>Fechado</td><td>2024-02-01</td><td>ERP Pro</td></tr>
      <tr><td>7</td><td>Carla Mendes</td><td>Varejo Central</td><td>9800.00</td><td>Em Negociação</td><td>2024-02-05</td><td>CRM Basic</td></tr>
      <tr><td>8</td><td>Diego Ramos</td><td>Logística Sul</td><td>18500.00</td><td>Fechado</td><td>2024-02-08</td><td>ERP Pro</td></tr>
      <tr><td>9</td><td>Ana Costa</td><td>Escritório Norte</td><td>6200.00</td><td>Em Negociação</td><td>2024-02-10</td><td>CRM Basic</td></tr>
      <tr><td>10</td><td>Bruno Silva</td><td>Fábrica Omega</td><td>45000.00</td><td>Fechado</td><td>2024-02-12</td><td>ERP Enterprise</td></tr>
      <tr><td>11</td><td>Carla Mendes</td><td>Serviços Delta</td><td>7300.00</td><td>Perdido</td><td>2024-02-14</td><td>CRM Pro</td></tr>
      <tr><td>12</td><td>Diego Ramos</td><td>Construção ABC</td><td>28700.00</td><td>Fechado</td><td>2024-02-18</td><td>ERP Enterprise</td></tr>
      <tr><td>13</td><td>Ana Costa</td><td>Saúde Plus</td><td>19400.00</td><td>Fechado</td><td>2024-02-20</td><td>ERP Pro</td></tr>
      <tr><td>14</td><td>Bruno Silva</td><td>Educação Futura</td><td>3200.00</td><td>Perdido</td><td>2024-02-22</td><td>CRM Basic</td></tr>
      <tr><td>15</td><td>Carla Mendes</td><td>Energia Limpa</td><td>52000.00</td><td>Fechado</td><td>2024-02-25</td><td>ERP Enterprise</td></tr>
    </tbody>
  </table>
</body>
</html>
"""


async def extract_crm_data(page: Page) -> list[dict]:
    """Extract all rows from the CRM table."""
    logger.info("Starting CRM table extraction...")

    rows = await page.query_selector_all("#crm-table tbody tr")
    records = []

    for row in rows:
        cells = await row.query_selector_all("td")
        values = [await cell.inner_text() for cell in cells]

        if len(values) == 7:
            records.append(
                {
                    "id": int(values[0]),
                    "vendedor": values[1].strip(),
                    "cliente": values[2].strip(),
                    "valor": float(values[3]),
                    "status": values[4].strip(),
                    "data": values[5].strip(),
                    "produto": values[6].strip(),
                }
            )

    logger.info(f"Extracted {len(records)} records from CRM.")
    return records


async def run_extraction() -> list[dict]:
    """Main extraction flow using Playwright headless browser."""
    tmp_file = Path("/tmp/crm_mock.html")
    tmp_file.write_text(CRM_HTML, encoding="utf-8")

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        page = await browser.new_page()

        logger.info("Navigating to CRM system...")
        await page.goto(f"file://{tmp_file}")
        await page.wait_for_selector("#crm-table")

        records = await extract_crm_data(page)

        await browser.close()
        tmp_file.unlink(missing_ok=True)

    return records


if __name__ == "__main__":
    data = asyncio.run(run_extraction())
    print(json.dumps(data, indent=2, ensure_ascii=False))
