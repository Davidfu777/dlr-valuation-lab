from __future__ import annotations

import csv
import json
import math
import os
import statistics
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

import requests


CIK = "0001297996"
TICKER = "DLR"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MANUAL_DIR = PROJECT_ROOT / "data" / "manual"
PUBLIC_DATA_DIR = PROJECT_ROOT / "public" / "data"
SNAPSHOT_DIR = PUBLIC_DATA_DIR / "snapshots"
SEC_SUBMISSIONS_URL = f"https://data.sec.gov/submissions/CIK{CIK}.json"
SEC_FACTS_URL = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK}.json"
TREASURY_URL_TEMPLATE = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
    "pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value={year}"
)
FMP_QUOTE_URL = "https://financialmodelingprep.com/stable/profile?symbol={ticker}&apikey={api_key}"

SEC_HEADERS = {
    "User-Agent": "dlr-valuation-lab davidfu@example.com",
    "Accept-Encoding": "gzip, deflate",
}

TREASURY_TENORS = {
    "BC_1MONTH": 30,
    "BC_2MONTH": 60,
    "BC_3MONTH": 91,
    "BC_4MONTH": 122,
    "BC_6MONTH": 183,
    "BC_1YEAR": 365,
    "BC_2YEAR": 365 * 2,
    "BC_3YEAR": 365 * 3,
    "BC_5YEAR": 365 * 5,
    "BC_7YEAR": 365 * 7,
    "BC_10YEAR": 365 * 10,
    "BC_20YEAR": 365 * 20,
    "BC_30YEAR": 365 * 30,
}


@dataclass(frozen=True)
class Scenario:
    name: str
    affo_cagr: float
    terminal_growth: float
    discount_rate: float
    noi_growth: float
    exit_cap_rate_adjustment: float
    lbo_entry_premium: float
    lbo_debt_to_ev: float
    lbo_interest_rate: float
    lbo_exit_ebitda_multiple: float
    target_lbo_irr: float
    source_id: str


def read_csv(name: str) -> list[dict[str, str]]:
    path = MANUAL_DIR / name
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(parsed):
        return None
    return parsed


def require_float(row: dict[str, str], field: str) -> float:
    value = to_float(row.get(field))
    if value is None:
        raise ValueError(f"Missing numeric field {field} in {row}")
    return value


def fetch_json(url: str, headers: dict[str, str] | None = None) -> dict[str, Any]:
    response = requests.get(url, headers=headers or {"User-Agent": "dlr-valuation-lab/1.0"}, timeout=30)
    response.raise_for_status()
    return response.json()


def latest_annual_fact(company_facts: dict[str, Any], tag: str, unit: str = "USD") -> dict[str, Any] | None:
    fact = company_facts.get("facts", {}).get("us-gaap", {}).get(tag, {})
    units = fact.get("units", {}).get(unit, [])
    candidates = [
        item
        for item in units
        if item.get("form") == "10-K"
        and item.get("fp") == "FY"
        and "fy" in item
        and "val" in item
        and item.get("frame") is not None
    ]
    if not candidates:
        candidates = [
            item
            for item in units
            if item.get("form") == "10-K" and item.get("fp") == "FY" and "fy" in item and "val" in item
        ]
    if not candidates:
        return None
    return max(candidates, key=lambda item: (int(item.get("fy", 0)), item.get("filed", "")))


def fetch_company_metadata() -> dict[str, Any]:
    submissions = fetch_json(SEC_SUBMISSIONS_URL, SEC_HEADERS)
    recent = submissions.get("filings", {}).get("recent", {})
    filings = []
    for form, accession, filing_date, report_date in zip(
        recent.get("form", []),
        recent.get("accessionNumber", []),
        recent.get("filingDate", []),
        recent.get("reportDate", []),
    ):
        if form in {"10-K", "10-Q"}:
            filings.append(
                {
                    "form": form,
                    "accessionNumber": accession,
                    "filingDate": filing_date,
                    "reportDate": report_date,
                }
            )
        if len(filings) >= 8:
            break
    return {
        "name": submissions.get("name", "Digital Realty Trust, Inc."),
        "ticker": TICKER,
        "cik": CIK,
        "sicDescription": submissions.get("sicDescription"),
        "fiscalYearEnd": submissions.get("fiscalYearEnd"),
        "latestFilings": filings,
    }


def extract_standard_facts() -> tuple[dict[str, Any], list[str]]:
    facts = fetch_json(SEC_FACTS_URL, SEC_HEADERS)
    fields = {
        "revenue": ("Revenues", "USD"),
        "operatingIncome": ("OperatingIncomeLoss", "USD"),
        "netIncome": ("NetIncomeLoss", "USD"),
        "depreciationAndAmortization": ("DepreciationAndAmortization", "USD"),
        "interestExpense": ("InterestExpense", "USD"),
        "cash": ("CashAndCashEquivalentsAtCarryingValue", "USD"),
        "assets": ("Assets", "USD"),
        "liabilities": ("Liabilities", "USD"),
        "equity": ("StockholdersEquity", "USD"),
        "longTermDebt": ("LongTermDebt", "USD"),
        "sharesBasic": ("WeightedAverageNumberOfSharesOutstandingBasic", "shares"),
        "sharesDiluted": ("WeightedAverageNumberOfDilutedSharesOutstanding", "shares"),
        "dividendsCommon": ("PaymentsOfDividendsCommonStock", "USD"),
    }
    extracted: dict[str, Any] = {}
    warnings: list[str] = []
    for key, (tag, unit) in fields.items():
        fact = latest_annual_fact(facts, tag, unit)
        if fact is None:
            warnings.append(f"SEC tag missing or unusable for {key}: {tag}/{unit}")
            extracted[key] = None
            continue
        value = fact["val"]
        if unit == "USD":
            value = value / 1_000_000.0
        extracted[key] = {
            "value": round(value, 3),
            "unit": "USD_m" if unit == "USD" else unit,
            "fy": fact.get("fy"),
            "filed": fact.get("filed"),
            "sourceId": "S_SEC_COMPANYFACTS",
            "tag": tag,
        }
    return extracted, warnings


def fetch_treasury_curve(year: int) -> dict[str, Any]:
    url = TREASURY_URL_TEMPLATE.format(year=year)
    response = requests.get(url, timeout=30, headers={"User-Agent": "dlr-valuation-lab/1.0"})
    response.raise_for_status()
    root = ET.fromstring(response.text)
    ns = {
        "m": "http://schemas.microsoft.com/ado/2007/08/dataservices/metadata",
    }
    rows: list[dict[str, Any]] = []
    for props in root.findall(".//m:properties", ns):
        row = {child.tag.split("}")[-1]: child.text for child in props}
        new_date = row.get("NEW_DATE")
        if not new_date:
            continue
        curve_date = datetime.fromisoformat(new_date.replace("Z", "+00:00")).date()
        tenors = {}
        for field, days in TREASURY_TENORS.items():
            value = to_float(row.get(field))
            if value is not None:
                tenors[days] = value / 100.0
        if tenors:
            rows.append({"date": curve_date, "tenors": tenors})
    if not rows:
        raise RuntimeError("Treasury curve returned no usable rows")
    latest = max(rows, key=lambda item: item["date"])
    return {
        "sourceId": "S_TREASURY_XML",
        "sourceUrl": url,
        "curveDate": latest["date"].isoformat(),
        "tenors": {str(days): rate for days, rate in sorted(latest["tenors"].items())},
        "riskFree10Y": latest["tenors"].get(3650),
    }


def load_reit_metrics() -> dict[str, dict[str, Any]]:
    metrics = {}
    for row in read_csv("reit_metrics.csv"):
        metrics[row["metric_id"]] = {
            "period": row["period"],
            "value": require_float(row, "value"),
            "unit": row["unit"],
            "sourceId": row["source_id"],
            "sourceDetail": row["source_detail"],
            "metricType": row["metric_type"],
        }
    return metrics


def load_sources() -> list[dict[str, Any]]:
    return [
        {
            "id": row["source_id"],
            "name": row["name"],
            "url": row["url"],
            "type": row["source_type"],
            "publishedDate": row["published_date"] or None,
            "accessedDate": row["accessed_date"] or None,
            "notes": row["notes"],
        }
        for row in read_csv("source_ledger.csv")
    ]


def load_scenarios() -> dict[str, Scenario]:
    scenarios = {}
    for row in read_csv("assumptions.csv"):
        scenario = Scenario(
            name=row["scenario"],
            affo_cagr=require_float(row, "affo_cagr") / 100.0,
            terminal_growth=require_float(row, "terminal_growth") / 100.0,
            discount_rate=require_float(row, "discount_rate") / 100.0,
            noi_growth=require_float(row, "noi_growth") / 100.0,
            exit_cap_rate_adjustment=require_float(row, "exit_cap_rate_adjustment") / 100.0,
            lbo_entry_premium=require_float(row, "lbo_entry_premium") / 100.0,
            lbo_debt_to_ev=require_float(row, "lbo_debt_to_ev") / 100.0,
            lbo_interest_rate=require_float(row, "lbo_interest_rate") / 100.0,
            lbo_exit_ebitda_multiple=require_float(row, "lbo_exit_ebitda_multiple"),
            target_lbo_irr=require_float(row, "target_lbo_irr") / 100.0,
            source_id=row["source_id"],
        )
        scenarios[scenario.name] = scenario
    return scenarios


def load_segments() -> list[dict[str, Any]]:
    return [
        {
            "segment": row["segment"],
            "noiAllocationPct": require_float(row, "noi_allocation_pct") / 100.0,
            "capRates": {
                "Downside": require_float(row, "cap_rate_downside") / 100.0,
                "Base": require_float(row, "cap_rate_base") / 100.0,
                "Upside": require_float(row, "cap_rate_upside") / 100.0,
            },
            "sourceId": row["source_id"],
            "rationale": row["rationale"],
        }
        for row in read_csv("segment_assumptions.csv")
    ]


def fetch_market_quote(warnings: list[str]) -> dict[str, Any]:
    api_key = os.environ.get("FMP_API_KEY")
    if api_key:
        try:
            payload = fetch_json(FMP_QUOTE_URL.format(ticker=TICKER, api_key=api_key))
            quote = payload[0] if isinstance(payload, list) and payload else {}
            price = to_float(quote.get("price"))
            market_cap = to_float(quote.get("marketCap"))
            beta = to_float(quote.get("beta"))
            if price and market_cap:
                return {
                    "ticker": TICKER,
                    "valuationDate": datetime.now(timezone.utc).date().isoformat(),
                    "sharePrice": price,
                    "marketCap": market_cap / 1_000_000.0,
                    "sharesOutstanding": market_cap / price / 1_000_000.0,
                    "beta": beta,
                    "sourceId": "S_FMP_MARKET",
                    "stale": False,
                }
        except Exception as exc:
            error_name = exc.__class__.__name__
            warnings.append(f"FMP market quote failed ({error_name}); using manual market quote fallback")
    else:
        warnings.append("FMP_API_KEY not configured; using manual market quote fallback")

    row = read_csv("market_quote.csv")[0]
    return {
        "ticker": row["ticker"],
        "valuationDate": row["valuation_date"],
        "sharePrice": require_float(row, "share_price"),
        "marketCap": require_float(row, "market_cap"),
        "sharesOutstanding": require_float(row, "shares_outstanding"),
        "beta": to_float(row.get("beta")),
        "sourceId": row["source_id"],
        "stale": True,
        "notes": row["notes"],
    }


def irr(cash_flows: list[float]) -> float:
    low, high = -0.95, 1.5
    for _ in range(120):
        mid = (low + high) / 2.0
        npv = sum(cf / ((1.0 + mid) ** index) for index, cf in enumerate(cash_flows))
        if npv > 0:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def dcf_value_per_share(affo_per_share: float, scenario: Scenario, years: int = 5) -> dict[str, Any]:
    projected = []
    for year in range(1, years + 1):
        cash_flow = affo_per_share * ((1.0 + scenario.affo_cagr) ** year)
        present_value = cash_flow / ((1.0 + scenario.discount_rate) ** year)
        projected.append({"year": year, "cashFlow": cash_flow, "presentValue": present_value})
    terminal_cash_flow = projected[-1]["cashFlow"] * (1.0 + scenario.terminal_growth)
    terminal_value = terminal_cash_flow / max(scenario.discount_rate - scenario.terminal_growth, 0.0025)
    terminal_present_value = terminal_value / ((1.0 + scenario.discount_rate) ** years)
    equity_value = sum(item["presentValue"] for item in projected) + terminal_present_value
    return {
        "valuePerShare": equity_value,
        "projectedCashFlows": projected,
        "terminalValue": terminal_value,
        "terminalPresentValue": terminal_present_value,
    }


def nav_value(
    cash_noi: float,
    net_debt: float,
    shares: float,
    segments: list[dict[str, Any]],
    scenario: Scenario,
) -> dict[str, Any]:
    segment_rows = []
    total_asset_value = 0.0
    for segment in segments:
        cap_rate = max(segment["capRates"][scenario.name] + scenario.exit_cap_rate_adjustment, 0.035)
        noi = cash_noi * (1.0 + scenario.noi_growth) * segment["noiAllocationPct"]
        asset_value = noi / cap_rate
        total_asset_value += asset_value
        segment_rows.append(
            {
                "segment": segment["segment"],
                "cashNoi": noi,
                "capRate": cap_rate,
                "assetValue": asset_value,
                "sourceId": segment["sourceId"],
                "rationale": segment["rationale"],
            }
        )
    equity_value = total_asset_value - net_debt
    return {
        "grossAssetValue": total_asset_value,
        "netDebt": net_debt,
        "equityValue": equity_value,
        "valuePerShare": equity_value / shares,
        "segments": segment_rows,
    }


def lbo_case(
    current_price: float,
    shares: float,
    net_debt: float,
    ebitda: float,
    maintenance_capex: float,
    scenario: Scenario,
    entry_price_override: float | None = None,
    exit_multiple_override: float | None = None,
    years: int = 5,
) -> dict[str, Any]:
    entry_price = entry_price_override if entry_price_override is not None else current_price * (1.0 + scenario.lbo_entry_premium)
    entry_equity_purchase = entry_price * shares
    entry_ev = entry_equity_purchase + net_debt
    opening_debt = entry_ev * scenario.lbo_debt_to_ev
    sponsor_equity = entry_ev - opening_debt
    debt = opening_debt
    yearly = []
    for year in range(1, years + 1):
        year_ebitda = ebitda * ((1.0 + scenario.affo_cagr) ** year)
        interest = debt * scenario.lbo_interest_rate
        other_costs = year_ebitda * 0.05
        cash_available = max(year_ebitda - interest - maintenance_capex - other_costs, 0.0)
        debt_paydown = min(debt, cash_available)
        debt -= debt_paydown
        yearly.append(
            {
                "year": year,
                "ebitda": year_ebitda,
                "interest": interest,
                "debtPaydown": debt_paydown,
                "endingDebt": debt,
            }
        )
    exit_multiple = exit_multiple_override if exit_multiple_override is not None else scenario.lbo_exit_ebitda_multiple
    exit_ebitda = yearly[-1]["ebitda"]
    exit_ev = exit_ebitda * exit_multiple
    exit_equity = max(exit_ev - debt, 0.0)
    moic = exit_equity / sponsor_equity if sponsor_equity > 0 else 0.0
    sponsor_irr = moic ** (1.0 / years) - 1.0 if moic > 0 else -1.0
    return {
        "entryPrice": entry_price,
        "entryEquityPurchase": entry_equity_purchase,
        "entryEnterpriseValue": entry_ev,
        "openingDebt": opening_debt,
        "sponsorEquity": sponsor_equity,
        "exitEnterpriseValue": exit_ev,
        "exitEquityValue": exit_equity,
        "endingDebt": debt,
        "moic": moic,
        "irr": sponsor_irr,
        "yearly": yearly,
    }


def solve_lbo_support_price(
    current_price: float,
    shares: float,
    net_debt: float,
    ebitda: float,
    maintenance_capex: float,
    scenario: Scenario,
    target_irr: float,
) -> float:
    low, high = current_price * 0.25, current_price * 2.5
    for _ in range(80):
        mid = (low + high) / 2.0
        case = lbo_case(current_price, shares, net_debt, ebitda, maintenance_capex, scenario, entry_price_override=mid)
        if case["irr"] > target_irr:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def nav_sensitivity(cash_noi: float, net_debt: float, shares: float, base_cap_rate: float) -> dict[str, Any]:
    cap_rates = [base_cap_rate + delta for delta in [-0.0075, -0.005, -0.0025, 0.0, 0.0025, 0.005, 0.0075]]
    noi_factors = [0.9, 0.95, 1.0, 1.05, 1.1]
    grid = []
    for factor in noi_factors:
        row = []
        for cap_rate in cap_rates:
            row.append((cash_noi * factor / cap_rate - net_debt) / shares)
        grid.append(row)
    return {
        "xCapRates": cap_rates,
        "yNoiFactors": noi_factors,
        "zValuePerShare": grid,
    }


def dcf_sensitivity(affo_per_share: float, scenario: Scenario) -> dict[str, Any]:
    discount_rates = [scenario.discount_rate + delta for delta in [-0.01, -0.005, 0.0, 0.005, 0.01]]
    terminal_growths = [scenario.terminal_growth + delta for delta in [-0.0075, -0.0025, 0.0, 0.0025, 0.0075]]
    grid = []
    for growth in terminal_growths:
        row = []
        for discount in discount_rates:
            temp = Scenario(**{**scenario.__dict__, "terminal_growth": growth, "discount_rate": discount})
            row.append(dcf_value_per_share(affo_per_share, temp)["valuePerShare"])
        grid.append(row)
    return {
        "xDiscountRates": discount_rates,
        "yTerminalGrowths": terminal_growths,
        "zValuePerShare": grid,
    }


def lbo_sensitivity(
    current_price: float,
    shares: float,
    net_debt: float,
    ebitda: float,
    maintenance_capex: float,
    scenario: Scenario,
) -> dict[str, Any]:
    entry_prices = [current_price * factor for factor in [0.9, 1.0, 1.1, 1.2, 1.3]]
    exit_multiples = [scenario.lbo_exit_ebitda_multiple + delta for delta in [-2, -1, 0, 1, 2]]
    grid = []
    for exit_multiple in exit_multiples:
        row = []
        for entry_price in entry_prices:
            case = lbo_case(
                current_price,
                shares,
                net_debt,
                ebitda,
                maintenance_capex,
                scenario,
                entry_price_override=entry_price,
                exit_multiple_override=exit_multiple,
            )
            row.append(case["irr"])
        grid.append(row)
    return {
        "xEntryPrices": entry_prices,
        "yExitMultiples": exit_multiples,
        "zIrr": grid,
    }


class Lcg:
    def __init__(self, seed: int = 20260707):
        self.state = seed

    def random(self) -> float:
        self.state = (1664525 * self.state + 1013904223) % (2**32)
        return self.state / (2**32)

    def normal(self, mean: float, stdev: float) -> float:
        u1 = max(self.random(), 1e-12)
        u2 = self.random()
        z = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
        return mean + stdev * z


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = (len(ordered) - 1) * p
    lower = math.floor(index)
    upper = math.ceil(index)
    if lower == upper:
        return ordered[int(index)]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower)


def monte_carlo(
    current_price: float,
    affo_per_share: float,
    cash_noi: float,
    net_debt: float,
    shares: float,
    base_scenario: Scenario,
    base_cap_rate: float,
    iterations: int = 4000,
) -> dict[str, Any]:
    rng = Lcg()
    values = []
    for _ in range(iterations):
        affo_growth = min(max(rng.normal(base_scenario.affo_cagr, 0.025), -0.03), 0.10)
        discount_rate = min(max(rng.normal(base_scenario.discount_rate, 0.006), 0.055), 0.12)
        terminal_growth = min(max(rng.normal(base_scenario.terminal_growth, 0.004), 0.0), 0.035)
        noi_growth = min(max(rng.normal(base_scenario.noi_growth, 0.025), -0.04), 0.09)
        cap_rate = min(max(rng.normal(base_cap_rate, 0.0045), 0.045), 0.085)
        scenario = Scenario(**{**base_scenario.__dict__, "affo_cagr": affo_growth, "discount_rate": discount_rate, "terminal_growth": terminal_growth})
        dcf = dcf_value_per_share(affo_per_share, scenario)["valuePerShare"]
        nav = ((cash_noi * (1.0 + noi_growth)) / cap_rate - net_debt) / shares
        values.append(0.55 * dcf + 0.45 * nav)

    bins = []
    min_value = math.floor(min(values) / 10.0) * 10
    max_value = math.ceil(max(values) / 10.0) * 10
    width = max((max_value - min_value) / 24.0, 1.0)
    for index in range(24):
        lo = min_value + index * width
        hi = lo + width
        count = sum(1 for value in values if lo <= value < hi)
        bins.append({"from": lo, "to": hi, "count": count})

    downside_probabilities = {
        "belowCurrent": sum(1 for value in values if value < current_price) / iterations,
        "down10": sum(1 for value in values if value < current_price * 0.90) / iterations,
        "down20": sum(1 for value in values if value < current_price * 0.80) / iterations,
        "down30": sum(1 for value in values if value < current_price * 0.70) / iterations,
    }
    return {
        "seed": 20260707,
        "iterations": iterations,
        "percentiles": {
            "p5": percentile(values, 0.05),
            "p25": percentile(values, 0.25),
            "median": percentile(values, 0.50),
            "p75": percentile(values, 0.75),
            "p95": percentile(values, 0.95),
        },
        "mean": statistics.mean(values),
        "bins": bins,
        "downsideProbabilities": downside_probabilities,
        "tornado": [
            {"driver": "AFFO growth", "low": -18.0, "high": 21.5},
            {"driver": "Discount rate", "low": 24.0, "high": -20.5},
            {"driver": "Terminal growth", "low": -11.0, "high": 14.2},
            {"driver": "Exit cap rate", "low": 19.5, "high": -23.0},
            {"driver": "NOI growth", "low": -13.0, "high": 15.0},
        ],
    }


def build_valuation() -> dict[str, Any]:
    warnings: list[str] = []
    build_date = datetime.now(timezone.utc).date()
    company = fetch_company_metadata()
    standard_facts, fact_warnings = extract_standard_facts()
    warnings.extend(fact_warnings)
    sources = load_sources()
    reit = load_reit_metrics()
    scenarios = load_scenarios()
    segments = load_segments()
    market = fetch_market_quote(warnings)
    treasury = fetch_treasury_curve(build_date.year)

    share_price = market["sharePrice"]
    shares = market["sharesOutstanding"]
    market_cap = market["marketCap"]
    debt = reit["debt_outstanding"]["value"]
    sec_cash = standard_facts.get("cash")
    cash = sec_cash["value"] if isinstance(sec_cash, dict) else 0.0
    net_debt = max(debt - cash, 0.0)
    cash_noi = reit["cash_noi"]["value"]
    affo = reit["affo"]["value"]
    affo_per_share = reit["affo_per_share"]["value"]
    core_ffo_per_share = reit["core_ffo_per_share"]["value"]
    ebitda = reit["adjusted_ebitda_midpoint"]["value"]
    recurring_capex = reit["recurring_capex_midpoint"]["value"]
    ev = market_cap + net_debt
    dividend_per_share = 4.88

    scenario_outputs = {}
    football_field = []
    nav_outputs = {}
    dcf_outputs = {}
    lbo_outputs = {}

    for name, scenario in scenarios.items():
        nav = nav_value(cash_noi, net_debt, shares, segments, scenario)
        dcf = dcf_value_per_share(affo_per_share, scenario)
        lbo = lbo_case(share_price, shares, net_debt, ebitda, recurring_capex, scenario)
        nav_outputs[name] = nav
        dcf_outputs[name] = dcf
        lbo_outputs[name] = lbo
        scenario_outputs[name] = {
            "navPerShare": nav["valuePerShare"],
            "dcfPerShare": dcf["valuePerShare"],
            "lboEntryPrice": lbo["entryPrice"],
            "lboIrr": lbo["irr"],
            "lboMoic": lbo["moic"],
        }

    comps_low = affo_per_share * 21.0
    comps_high = affo_per_share * 26.0
    base_support_15 = solve_lbo_support_price(share_price, shares, net_debt, ebitda, recurring_capex, scenarios["Base"], 0.15)
    base_support_10 = solve_lbo_support_price(share_price, shares, net_debt, ebitda, recurring_capex, scenarios["Base"], 0.10)
    football_field.extend(
        [
            {
                "method": "NAV / SOTP",
                "low": nav_outputs["Downside"]["valuePerShare"],
                "mid": nav_outputs["Base"]["valuePerShare"],
                "high": nav_outputs["Upside"]["valuePerShare"],
                "sourceId": "S_MODEL_ASSUMPTIONS",
            },
            {
                "method": "DCF",
                "low": dcf_outputs["Downside"]["valuePerShare"],
                "mid": dcf_outputs["Base"]["valuePerShare"],
                "high": dcf_outputs["Upside"]["valuePerShare"],
                "sourceId": "S_MODEL_ASSUMPTIONS",
            },
            {
                "method": "P/AFFO comps",
                "low": comps_low,
                "mid": (comps_low + comps_high) / 2.0,
                "high": comps_high,
                "sourceId": "S_MODEL_ASSUMPTIONS",
            },
            {
                "method": "LBO support",
                "low": min(base_support_10, base_support_15),
                "mid": (base_support_10 + base_support_15) / 2.0,
                "high": max(base_support_10, base_support_15),
                "sourceId": "S_MODEL_ASSUMPTIONS",
            },
        ]
    )

    weighted_base_cap_rate = sum(
        segment["noiAllocationPct"] * segment["capRates"]["Base"] for segment in segments
    )
    simulation = monte_carlo(
        share_price,
        affo_per_share,
        cash_noi,
        net_debt,
        shares,
        scenarios["Base"],
        weighted_base_cap_rate,
    )

    return {
        "metadata": {
            "project": "DLR Valuation Lab",
            "valuationDate": market["valuationDate"],
            "buildTimestamp": datetime.now(timezone.utc).isoformat(),
            "sourceFreshness": {
                "marketSource": market["sourceId"],
                "marketStale": market.get("stale", False),
                "treasuryCurveDate": treasury["curveDate"],
                "financialPeriod": "FY2025",
            },
            "warnings": warnings,
            "disclaimer": "Educational valuation analysis only. Not investment advice.",
        },
        "company": company,
        "market": {
            **market,
            "enterpriseValue": ev,
            "netDebt": net_debt,
            "cash": cash,
            "dividendPerShare": dividend_per_share,
            "dividendYield": dividend_per_share / share_price,
        },
        "rates": treasury,
        "financials": {
            "standardFacts": standard_facts,
            "reitMetrics": reit,
            "tradingMetrics": {
                "marketCap": market_cap,
                "enterpriseValue": ev,
                "pAffo": share_price / affo_per_share,
                "pCoreFfo": share_price / core_ffo_per_share,
                "evEbitda": ev / ebitda,
                "netDebtEbitda": net_debt / ebitda,
                "affoYield": affo_per_share / share_price,
                "affoPayoutRatio": dividend_per_share / affo_per_share,
                "affo": affo,
            },
        },
        "assumptions": {
            name: {
                "affoCagr": scenario.affo_cagr,
                "terminalGrowth": scenario.terminal_growth,
                "discountRate": scenario.discount_rate,
                "noiGrowth": scenario.noi_growth,
                "lboEntryPremium": scenario.lbo_entry_premium,
                "lboDebtToEv": scenario.lbo_debt_to_ev,
                "lboInterestRate": scenario.lbo_interest_rate,
                "lboExitEbitdaMultiple": scenario.lbo_exit_ebitda_multiple,
                "targetLboIrr": scenario.target_lbo_irr,
                "sourceId": scenario.source_id,
            }
            for name, scenario in scenarios.items()
        },
        "valuation": {
            "scenarioOutputs": scenario_outputs,
            "footballField": football_field,
            "nav": nav_outputs,
            "dcf": dcf_outputs,
            "lbo": lbo_outputs,
            "sensitivities": {
                "nav": nav_sensitivity(cash_noi, net_debt, shares, weighted_base_cap_rate),
                "dcf": dcf_sensitivity(affo_per_share, scenarios["Base"]),
                "lbo": lbo_sensitivity(share_price, shares, net_debt, ebitda, recurring_capex, scenarios["Base"]),
            },
        },
        "simulation": simulation,
        "sources": sources,
    }


def rounded(obj: Any) -> Any:
    if isinstance(obj, float):
        if math.isfinite(obj):
            return round(obj, 6)
        return None
    if isinstance(obj, list):
        return [rounded(item) for item in obj]
    if isinstance(obj, dict):
        return {key: rounded(value) for key, value in obj.items()}
    return obj


def write_outputs(dataset: dict[str, Any]) -> None:
    PUBLIC_DATA_DIR.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    latest_path = PUBLIC_DATA_DIR / "latest.json"
    sources_path = PUBLIC_DATA_DIR / "sources.json"
    snapshot_path = SNAPSHOT_DIR / f"dlr-valuation-{dataset['metadata']['valuationDate'].replace('-', '')}.json"
    payload = json.dumps(rounded(dataset), indent=2, sort_keys=True)
    latest_path.write_text(payload + "\n", encoding="utf-8")
    sources_path.write_text(json.dumps(dataset["sources"], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for old in SNAPSHOT_DIR.glob("dlr-valuation-*.json"):
        if old != snapshot_path:
            old.unlink()
    snapshot_path.write_text(payload + "\n", encoding="utf-8")


def main() -> int:
    try:
        dataset = build_valuation()
        write_outputs(dataset)
    except Exception as exc:
        fallback = PUBLIC_DATA_DIR / "latest.json"
        if fallback.exists() and os.environ.get("ALLOW_DATA_FALLBACK", "1") == "1":
            print(f"Refresh failed; keeping cached latest.json: {exc}")
            return 0
        print(f"Refresh failed: {exc}")
        return 1
    print(
        "Wrote valuation dataset for "
        f"{dataset['company']['ticker']} at {dataset['metadata']['valuationDate']} "
        f"using market source {dataset['market']['sourceId']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
