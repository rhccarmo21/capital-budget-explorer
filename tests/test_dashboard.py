from capital_budget_explorer.dashboard import summarize


def test_weighted_aggregation():
    rows = [
        {
            "amount": "100.00",
            "ibge_population": "10",
            "dca_population": "20",
        },
        {
            "amount": "300.00",
            "ibge_population": "20",
            "dca_population": "20",
        },
    ]

    result = summarize(rows)

    assert result["amount"] == "400.00"
    assert result["ibge_per_capita"] == "13.33"
    assert result["dca_per_capita"] == "10.00"


def test_missing_population_is_not_included():
    result = summarize(
        [
            {
                "amount": "100.00",
                "ibge_population": "10",
                "dca_population": "10",
            },
            {
                "amount": None,
                "ibge_population": "100",
                "dca_population": "100",
            },
        ]
    )

    assert result["selected"] == 2
    assert result["observed"] == 1
    assert result["ibge_population"] == 10
    assert result["ibge_per_capita"] == "10.00"


def test_no_observations():
    result = summarize([])

    assert result["amount"] is None
    assert result["ibge_per_capita"] is None
    assert result["observed"] == 0
