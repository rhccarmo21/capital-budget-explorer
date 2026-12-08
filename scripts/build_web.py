"""Build a web interface that queries the local fiscal API."""

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PKG = ROOT / "src/capital_budget_explorer"

SOURCE = ROOT / "reports/outputs/dashboard-v1"

OUT = ROOT / "reports/outputs/web-v1"


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new, 1)


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def main():
    OUT.mkdir(exist_ok=False)

    template = (PKG / "dashboard.html").read_text(encoding="utf-8")

    html = replace_once(
        template,
        '<script type="application/json" id="dashboard-data">'
        "__DASHBOARD_DATA__</script>",
        "",
    )

    html = replace_once(
        html,
        "const data = JSON.parse(\n"
        '    document.getElementById("dashboard-data").textContent\n'
        ");",
        """
async function getJSON(url) {
    const response = await fetch(url, {cache: "no-store"});

    if (!response.ok) {
        throw new Error("HTTP " + response.status);
    }

    return response.json();
}

async function boot() {
const data = await getJSON("/api/v1/metadata");

let view = null;
let generation = 0;
""",
    )

    html = replace_once(
        html,
        "function currentView() {\n"
        '    return data.views[$("region").value + "|" + '
        '$("function").value];\n'
        "}",
        "function currentView() { return view; }",
    )

    html = replace_once(
        html,
        "function render() {",
        "function renderView() {",
    )

    html = replace_once(
        html,
        '<section class="kpis" id="summary" aria-live="polite"></section>',
        '<p id="service-status" role="status" aria-live="polite">'
        "Conectando à API...</p>\n"
        '<section class="kpis" id="summary" aria-live="polite"></section>',
    )

    html = replace_once(
        html,
        '<button id="export">',
        '<button id="export" disabled>',
    )

    html = replace_once(
        html,
        'for (const id of ["region", "function", "denominator", "metric"]) {',
        """
async function render() {
    const request = ++generation;

    $("export").disabled = true;
    $("service-status").textContent = "Consultando API...";
    $("summary").replaceChildren();
    $("results").replaceChildren();

    const params = new URLSearchParams({
        region: $("region").value,
        function: $("function").value
    });

    try {
        const result = await getJSON(
            "/api/v1/indicators?" + params.toString()
        );

        if (request !== generation) return;

        view = result;
        renderView();

        $("export").disabled = false;
        $("service-status").textContent =
            "API conectada — consulta concluída.";

    } catch (error) {
        if (request !== generation) return;

        view = null;

        $("service-status").textContent =
            "Consulta indisponível: " + error.message;
    }
}

for (const id of ["region", "function", "denominator", "metric"]) {
""",
    )

    html = replace_once(
        html,
        "\nrender();\n</script>",
        """
await render();
}

boot().catch(error => {
    document.getElementById("service-status").textContent =
        "API indisponível: " + error.message;
});
</script>""",
    )

    assert "__DASHBOARD_DATA__" not in html
    assert "data.views" not in html
    assert "fetch(url" in html

    (OUT / "index.html").write_text(html, encoding="utf-8")

    shutil.copy2(
        SOURCE / "dashboard-data.json",
        OUT / "dashboard-data.json",
    )

    shutil.copy2(
        PKG / "api.py",
        OUT / "server.py",
    )

    payload = json.loads((OUT / "dashboard-data.json").read_text())

    assert len(payload["views"]) == 168

    assert digest(OUT / "dashboard-data.json") == digest(SOURCE / "dashboard-data.json")

    validation = {
        "product": "Capital Budget Explorer",
        "interface": "web-v1",
        "architecture": "local_http_client_server",
        "source_research_commit": payload["source_commit"],
        "data_snapshot_sha256": digest(OUT / "dashboard-data.json"),
        "available_views": len(payload["views"]),
        "standalone_dashboard_modified": False,
        "data_embedded_in_web_html": False,
        "runtime_dependencies": "Python standard library",
        "browser_interaction_tested": False,
    }

    with (OUT / "validation.json").open("x", encoding="utf-8") as file:
        json.dump(
            validation,
            file,
            indent=2,
            ensure_ascii=False,
        )
        file.write("\n")

    print(json.dumps(validation, indent=2))


if __name__ == "__main__":
    main()
