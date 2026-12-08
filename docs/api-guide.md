# Capital Budget Explorer - Web API v1

## Architecture

The original standalone dashboard is preserved.

The web application queries a read-only HTTP API
using same-origin JSON requests.

The API uses the Python standard library and
binds exclusively to the loopback interface.

## Endpoints

GET /
GET /health
GET /api/v1/metadata
GET /api/v1/indicators

Query parameters:

- region: all or a region available in metadata.
- function: total or a function code in metadata.

Example:

/api/v1/indicators?region=Norte&function=10

## Data contract

Monetary amounts and derived financial measures
are transported as decimal strings.

Unreported observations remain null.

Aggregations were precomputed with Decimal.

No arbitrary SQL or filesystem queries are exposed.

## Local execution

python3 server.py --port 8765

Open http://127.0.0.1:8765 in a browser.

Stop the service with Ctrl+C.

## Validation

HTTP integration tests exercise every available
region-function combination.

Invalid parameters and unauthorized host headers
are rejected.

JavaScript syntax validation is separate from
browser interaction testing.

## Deployment scope

Local analytical demonstration only.

The standard-library HTTP server is not intended
for public production deployment.

Authentication and TLS are not implemented. Public service deployment is outside the scope of this demonstration.
