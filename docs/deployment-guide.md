# Capital Budget Explorer - Deployment Guide

## Standalone edition

Open dashboard-v1/index.html in a compatible browser.

No application server is required.

## Client-server edition

Python 3.12 is recommended.

Run:

python3 web-v1/server.py --port 8765

Open:

http://127.0.0.1:8765

Stop the server with Ctrl+C.

The service binds exclusively to the local loopback
interface. It does not require external services.

## API verification

python3 web-v1/server.py --check

## Integrity

Run sha256sum -c SHA256SUMS inside each product
directory before distribution or restoration.

## Browser validation

An isolated copy of each interface is exercised
in Chromium using an appended test harness.

Original application scripts are not replaced.

Five functional scenarios per interface are tested.

CSV contents are captured at the Blob creation stage
and compared with the source data.

Actual file download through the browser and
independent visual inspection remain unverified.

## Deployment limitations

The application is intended for local demonstration
and analytical use.

No public production deployment is authorized.

Authentication, TLS and production server hardening
would be required for a public service.
