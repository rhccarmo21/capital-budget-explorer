# Capital Budget Explorer

[English](#english) · [Português](#português)

---

## English

**Roberto Cunha | Public Management, Data Science and Applied AI**

## Project overview

Interactive fiscal intelligence application with standalone HTML and local HTTP API editions.

## Institutional results

168 region-function views; 22 software tests; 10 browser scenarios across two interfaces.

## Limitations

Local demonstration application. No production security or accessibility audit.

## Development disclosure

Developed through hands-on technical work with AI assistance.

## Quick start: source-code tests

From a source checkout on Linux, with Python 3.12.16 and uv installed:

    uv sync --locked
    uv run --locked pytest
    uv run --locked ruff check .

The included tests use small fixtures and do not require the original
fiscal data or language model. For functions requiring a dataset root,
copy `.env.example` to `.env` and set `DATASETS_ROOT` to an existing
absolute path; also export the variable in your shell. Never commit `.env`.

## Reproduction

See [Reproduction Guide](docs/REPRODUCTION.md) for the exact layout,
prerequisites, commands and limitations.

The reported institutional results were obtained with preserved inputs
and locked dependencies. This is a source-code release, not a complete
scientific archive. Original data, generated products, model weights
and runtime binaries are not included. Independent end-to-end
reproduction from this release alone has not been demonstrated.

## Licensing

See [LICENSE-SCOPE.md](LICENSE-SCOPE.md). MIT applies to the original
software and tests in `src/`, `scripts/` and `tests/` to the extent
the author holds the necessary rights. The MIT text is in those
directories. Other materials are not licensed under that grant.
Third-party dependencies and data retain their own terms.

---

## Português

### Explorador de orçamento das capitais

Aplicação interativa de inteligência fiscal, com edição HTML autônoma e edição baseada em API HTTP local. A proposta é facilitar a exploração de informações orçamentárias por recortes regionais e funcionais.

**Verificação institucional relatada:** 168 visões região-função, 22 testes de software e dez cenários de navegador em duas interfaces.

### Validação e utilização

Em Linux, com Python 3.12.16 e uv, execute os comandos da seção inglesa para validar o código. Esses comandos executam testes, não iniciam a aplicação. O [guia de reprodução](docs/REPRODUCTION.md) contém os requisitos e procedimentos específicos. Os testes usam pequenas amostras e não exigem os dados fiscais originais nem modelo de linguagem. Quando necessário, configure `DATASETS_ROOT` em `.env` e no shell; não versione `.env`.

### Limites e autoria

Aplicação demonstrativa local, sem auditoria de segurança de produção ou acessibilidade. A publicação distribui código-fonte; dados originais, produtos gerados, pesos de modelos e binários não estão incluídos. Reprodução independente integral não demonstrada apenas com esta versão. Desenvolvimento com assistência de IA. Consulte [escopo da licença](LICENSE-SCOPE.md): MIT para software original e testes nos diretórios especificados, respeitados os direitos de terceiros.
