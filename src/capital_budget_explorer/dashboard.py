"""Build a self-contained fiscal intelligence dashboard."""

import csv
import hashlib
import json
from collections import defaultdict
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT.parent
    / "brazilian-capital-budget-priorities"
    / "data/processed/capitals-2024-v1"
)

OUT = ROOT / "reports/outputs/dashboard-v1"

CENT = Decimal("0.01")


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def summarize(rows):
    observed = [row for row in rows if row["amount"] is not None]

    amount = sum(
        (Decimal(row["amount"]) for row in observed),
        Decimal("0.00"),
    )

    result = {
        "selected": len(rows),
        "observed": len(observed),
        "amount": str(amount) if observed else None,
    }

    for denominator in ("ibge", "dca"):
        population = sum(int(row[f"{denominator}_population"]) for row in observed)

        result[f"{denominator}_population"] = population

        result[f"{denominator}_per_capita"] = (
            str((amount / population).quantize(CENT)) if population else None
        )

    return result


def build_payload():
    totals = read_csv(SOURCE / "capital-totals.csv")
    functions = read_csv(SOURCE / "functional-indicators.csv")

    assert len(totals) == 26
    assert len(functions) == 521

    by_code = {row["municipality_code"]: row for row in totals}

    assert len(by_code) == 26

    amounts = defaultdict(lambda: Decimal("0.00"))
    observed = {}
    labels = defaultdict(set)

    for row in functions:
        code = row["municipality_code"]
        function = row["function_code"]
        key = (code, function)

        assert key not in observed
        assert code in by_code
        assert row["year"] == "2024"
        assert row["stage"] == "liquidated"

        for field in ("ibge_population", "dca_population"):
            assert row[field] == by_code[code][field]

        observed[key] = row
        labels[function].add(row["function_label"])

        amounts[code] += Decimal(row["expenditure_brl"])

    assert len(labels) == 27

    for code, total in by_code.items():
        assert total["year"] == "2024"
        assert total["stage"] == "liquidated"

        assert int(total["ibge_population"]) > 0
        assert int(total["dca_population"]) > 0

        assert amounts[code] == Decimal(total["expenditure_brl"])

    options = [{"code": "total", "label": "Despesa total"}]

    for code, names in sorted(labels.items()):
        options.append(
            {
                "code": code,
                "label": sorted(names)[0],
            }
        )

    regions = sorted({row["region"] for row in totals})

    views = {}

    for region in ["all", *regions]:
        for option in options:
            function = option["code"]
            rows = []

            for total in totals:
                if region != "all" and total["region"] != region:
                    continue

                code = total["municipality_code"]

                source = (
                    total if function == "total" else observed.get((code, function))
                )

                rows.append(
                    {
                        "code": code,
                        "capital": total["municipality_name"],
                        "region": total["region"],
                        "year": 2024,
                        "function": function,
                        "ibge_population": total["ibge_population"],
                        "dca_population": total["dca_population"],
                        "amount": (source["expenditure_brl"] if source else None),
                        "ibge_per_capita": (
                            source["ibge_per_capita_brl"] if source else None
                        ),
                        "dca_per_capita": (
                            source["dca_per_capita_brl"] if source else None
                        ),
                        "share": (
                            "100.0000"
                            if function == "total"
                            else source["expenditure_share_pct"]
                            if source
                            else None
                        ),
                        "status": ("observed" if source else "not_reported"),
                    }
                )

            views[f"{region}|{function}"] = {
                "rows": rows,
                "summary": summarize(rows),
            }

    total = views["all|total"]["summary"]

    assert total["amount"] == "293759627893.72"
    assert total["ibge_population"] == 46192631
    assert total["ibge_per_capita"] == "6359.45"
    assert total["dca_per_capita"] == "6419.57"

    sanitation = views["all|17"]

    assert sanitation["summary"]["observed"] == 24

    assert {
        row["capital"] for row in sanitation["rows"] if row["status"] == "not_reported"
    } == {"Natal", "Campo Grande"}

    return {
        "version": "0.1.0",
        "year": 2024,
        "source_commit": "1391016",
        "source_manifest_sha256": digest(SOURCE / "SHA256SUMS"),
        "source_hashes": {
            name: digest(SOURCE / name)
            for name in (
                "capital-totals.csv",
                "functional-indicators.csv",
            )
        },
        "function_labels": {code: sorted(names) for code, names in labels.items()},
        "regions": regions,
        "functions": options,
        "views": views,
    }


class DashboardParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.capture = False
        self.embedded = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if "id" in attrs:
            assert attrs["id"] not in self.ids
            self.ids.add(attrs["id"])

        if tag == "script" and attrs.get("id") == "dashboard-data":
            self.capture = True

        assert "src" not in attrs
        assert "href" not in attrs

    def handle_data(self, data):
        if self.capture:
            self.embedded.append(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.capture = False


def main():
    payload = build_payload()

    OUT.mkdir(exist_ok=False)

    data = json.dumps(
        payload,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )

    safe_data = data.replace("<", "\\u003c").replace(">", "\\u003e")

    template = Path(__file__).with_name("dashboard.html").read_text()

    assert template.count("__DASHBOARD_DATA__") == 1

    html = template.replace("__DASHBOARD_DATA__", safe_data)

    parser = DashboardParser()
    parser.feed(html)
    parser.close()

    assert json.loads("".join(parser.embedded)) == payload

    assert {
        "region",
        "function",
        "denominator",
        "metric",
        "results",
        "summary",
        "export",
        "dashboard-data",
    } <= parser.ids

    (OUT / "index.html").write_text(html, encoding="utf-8")
    (OUT / "dashboard-data.json").write_text(data, encoding="utf-8")

    validation = {
        "capitals": 26,
        "observed_functional_indicators": 521,
        "distinct_functions": 27,
        "filter_combinations": len(payload["views"]),
        "source_commit": payload["source_commit"],
        "source_hashes": payload["source_hashes"],
        "national_cohort_summary": payload["views"]["all|total"]["summary"],
        "missing_values_imputed": False,
        "decimal_aggregation": True,
        "embedded_json_equivalence": True,
        "external_resources": False,
        "browser_interaction_tested": False,
    }

    (OUT / "validation.json").write_text(
        json.dumps(validation, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(validation, indent=2, ensure_ascii=False))
    print("Dashboard build: PASSED")


if __name__ == "__main__":
    main()
