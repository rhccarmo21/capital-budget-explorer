"""Exercise actual browser interactions on isolated product copies."""

import argparse
import csv
import hashlib
import io
import json
import re
import runpy
import shutil
import subprocess
import tempfile
import threading
from html import unescape
from pathlib import Path

HARNESS = r"""
(async function () {
    const $ = id => document.getElementById(id);

    const cases = __TEST_CASES__;

    const brl = new Intl.NumberFormat("pt-BR", {
        style: "currency", currency: "BRL"
    });

    const money = v => v === null
        ? "Não reportado" : brl.format(Number(v));

    const results = [];

    function check(condition, message) {
        if (!condition) throw new Error(message);
    }

    function finish(result) {
        const node = document.createElement("pre");
        node.id = "browser-test-result";
        node.textContent = JSON.stringify(result);
        document.body.append(node);
    }

    async function waitReady() {
        for (let i = 0; i < 300; i++) {
            const status = $("service-status");

            const ready = status
                ? status.textContent.includes("consulta concluída")
                : $("results").children.length > 0;

            if (ready && !$("export").disabled) return;

            await new Promise(resolve => setTimeout(resolve, 30));
        }

        throw new Error("Interface did not become ready");
    }

    function validateView(item) {
        const metric = item.metric === "per_capita"
            ? item.denominator + "_per_capita"
            : item.metric;

        const expected = [...item.rows].sort((a, b) => {
            if (a[metric] === null)
                return b[metric] === null ? 0 : 1;
            if (b[metric] === null) return -1;
            return Number(b[metric]) - Number(a[metric]);
        });

        const actual = [...$("results").children];

        check(actual.length === expected.length,
            item.name + ": row count");

        expected.forEach((row, i) => {
            const cells = actual[i].children;

            check(cells[0].textContent === row.capital,
                item.name + ": capital ordering");

            check(cells[1].textContent === row.region,
                item.name + ": region");

            check(cells[2].textContent === money(row.amount),
                item.name + ": amount");

            check(cells[3].textContent ===
                money(row[item.denominator + "_per_capita"]),
                item.name + ": per capita");

            if (row[metric] === null) {
                check(cells[5].textContent === "Sem registro",
                    item.name + ": missing observation");
            }
        });

        const kpis = [...$("summary").querySelectorAll("strong")]
            .map(node => node.textContent);

        const summary = item.summary;

        check(kpis.length === 4, item.name + ": KPI count");

        check(kpis[0] === summary.observed + "/" + summary.selected,
            item.name + ": coverage");

        check(kpis[1] === money(summary.amount),
            item.name + ": aggregate amount");

        check(kpis[2] === new Intl.NumberFormat("pt-BR").format(
            summary[item.denominator + "_population"]),
            item.name + ": aggregate population");

        check(kpis[3] === money(
            summary[item.denominator + "_per_capita"]),
            item.name + ": weighted expenditure");

        results.push({
            name: item.name,
            rows: actual.length,
            observed: summary.observed,
            passed: true
        });
    }

    async function captureExport() {
        let blob = null;
        let filename = null;

        const originalCreate = URL.createObjectURL;
        const originalClick = HTMLAnchorElement.prototype.click;

        URL.createObjectURL = function (value) {
            blob = value;
            return originalCreate.call(URL, value);
        };

        HTMLAnchorElement.prototype.click = function () {
            filename = this.download;
        };

        try {
            $("export").click();

            check(blob instanceof Blob, "CSV blob missing");
            check(filename.endsWith(".csv"), "CSV filename");

            return {
                filename,
                content: await blob.text()
            };

        } finally {
            URL.createObjectURL = originalCreate;
            HTMLAnchorElement.prototype.click = originalClick;
        }
    }

    try {
        await waitReady();

        check($("region").options.length === 6,
            "Region options");

        check($("function").options.length === 28,
            "Function options");

        let exported = null;

        for (const item of cases) {
            if (item.changed) {
                for (const field of [
                    "region", "function", "denominator", "metric"
                ]) {
                    $(field).value = item[field];
                }

                $(item.changed).dispatchEvent(
                    new Event("change", {bubbles: true})
                );
            }

            await waitReady();
            validateView(item);

            if (item.name === "sanitation") {
                exported = await captureExport();
            }
        }

        check(exported !== null, "Export not exercised");

        finish({
            passed: true,
            cases: results,
            exported
        });

    } catch (error) {
        finish({
            passed: false,
            error: error.message,
            cases: results
        });
    }
})();
"""


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def browser_executable():
    for name in ("chromium", "chromium-browser", "google-chrome"):
        path = shutil.which(name)

        if path:
            return path

    raise RuntimeError("Compatible Chromium browser not found")


def build_cases(payload):
    cases = []

    specifications = [
        ("default", "all", "total", "ibge", "per_capita", None),
        ("dca", "all", "total", "dca", "per_capita", "denominator"),
        ("sanitation", "all", "17", "ibge", "per_capita", "function"),
        ("north_health", "Norte", "10", "ibge", "amount", "region"),
        ("health_share", "Norte", "10", "ibge", "share", "metric"),
    ]

    for name, region, function, denominator, metric, changed in specifications:
        view = payload["views"][f"{region}|{function}"]

        cases.append(
            {
                "name": name,
                "region": region,
                "function": function,
                "denominator": denominator,
                "metric": metric,
                "changed": changed,
                **view,
            }
        )

    return cases


def instrument(source, destination, cases):
    html = source.read_text(encoding="utf-8")

    assert html.count("</body>") == 1

    expected = json.dumps(cases, ensure_ascii=False, allow_nan=False).replace(
        "<", "\\u003c"
    )

    script = HARNESS.replace("__TEST_CASES__", expected)

    result = html.replace(
        "</body>",
        f"<script>{script}</script>\n</body>",
        1,
    )

    destination.write_text(result, encoding="utf-8")


def run_browser(browser, address, profile):
    command = [
        browser,
        "--headless",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-networking",
        "--no-proxy-server",
        f"--user-data-dir={profile}",
        "--virtual-time-budget=30000",
        "--dump-dom",
        address,
    ]

    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=90,
        check=False,
    )

    match = re.search(
        r'<pre id="browser-test-result">(.*?)</pre>',
        completed.stdout,
        re.DOTALL,
    )

    if completed.returncode != 0 or not match:
        print("Browser return code:", completed.returncode)
        print(completed.stderr[-4000:])

        raise RuntimeError("Browser test result unavailable")

    result = json.loads(unescape(match.group(1)))

    assert result["passed"], result

    return result


def validate_export(result, payload):
    content = result["exported"]["content"].lstrip("\ufeff")

    reader = csv.DictReader(io.StringIO(content))

    actual = list(reader)

    expected = payload["views"]["all|17"]["rows"]

    assert len(actual) == len(expected) == 26

    by_code = {row["code"]: row for row in actual}

    assert len(by_code) == 26

    for row in expected:
        exported = by_code[row["code"]]

        for field, value in row.items():
            assert exported[field] == ("" if value is None else str(value)), (
                row["capital"],
                field,
            )

    missing = {row["capital"] for row in actual if row["status"] == "not_reported"}

    assert missing == {"Natal", "Campo Grande"}

    return {
        "csv_rows_verified": len(actual),
        "missing_observations_preserved": sorted(missing),
        "browser_blob_content_verified": True,
        "actual_disk_download_tested": False,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("standalone", type=Path)
    parser.add_argument("web", type=Path)
    parser.add_argument("output", type=Path)

    args = parser.parse_args()

    browser = browser_executable()

    print("Browser:", browser)

    payload = json.loads((args.standalone / "dashboard-data.json").read_text())

    assert digest(args.standalone / "dashboard-data.json") == digest(
        args.web / "dashboard-data.json"
    )

    cases = build_cases(payload)

    evidence = []

    with tempfile.TemporaryDirectory(
        prefix="browser-test-",
        dir=args.output.parent,
    ) as temporary:
        root = Path(temporary)

        for name, directory in (
            ("standalone", args.standalone),
            ("web", args.web),
        ):
            print("=== BROWSER:", name, "===", flush=True)

            test_root = root / name

            test_root.mkdir()

            instrument(
                directory / "index.html",
                test_root / "index.html",
                cases,
            )

            if name == "standalone":
                result = run_browser(
                    browser,
                    (test_root / "index.html").as_uri(),
                    root / "profile-standalone",
                )

            else:
                shutil.copy2(
                    directory / "dashboard-data.json",
                    test_root / "dashboard-data.json",
                )

                server_module = runpy.run_path(str(directory / "server.py"))

                make_server = server_module["make_server"]

                with make_server(test_root, 0, quiet=True) as server:
                    thread = threading.Thread(
                        target=server.serve_forever,
                        daemon=True,
                    )

                    thread.start()

                    try:
                        result = run_browser(
                            browser,
                            f"http://127.0.0.1:{server.server_port}",
                            root / "profile-web",
                        )

                    finally:
                        server.shutdown()
                        thread.join(timeout=5)

            entry = {
                "interface": name,
                "source_html_sha256": digest(directory / "index.html"),
                "cases": result["cases"],
                **validate_export(result, payload),
            }

            evidence.append(entry)

            print(json.dumps(entry, indent=2, ensure_ascii=False))

    report = {
        "product": "Capital Budget Explorer",
        "browser": browser,
        "browser_interactions_passed": True,
        "interfaces_tested": 2,
        "functional_scenarios_passed": sum(len(item["cases"]) for item in evidence),
        "test_harness_appended_to_isolated_copies": True,
        "original_product_modified": False,
        "independent_visual_review_performed": False,
        "actual_disk_download_tested": False,
        "results": evidence,
    }

    with args.output.open("x", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )
        file.write("\n")

    print("Browser acceptance: PASSED")


if __name__ == "__main__":
    main()
