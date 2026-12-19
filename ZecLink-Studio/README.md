# ZecLink Studio

**A local-first Zcash payment-request generator, validator and QR workstation.**

Zcash Build Weekend 2026 · **Track VI — Developer Tools & Infrastructure** · Version 1.0.0

## Team and license

- Intended participant: **Zaki Sadaqatzada** — project owner, reviewer and demo presenter. Confirm the team roster before submission; add any actual teammates and their roles.
- Source license: MIT (see LICENSE). The bundled QR Code encoder retains its separate third-party notices under static/vendor/.
- Significant AI assistance: ChatGPT generated the application, tests, documentation and preliminary test execution. The participant must personally review, understand, run and validate it before submitting. Do not claim unaided authorship.
- Prior work: no existing user project was provided. This prototype was generated during the December 19, 2026 Build Weekend. ZIP specifications, published example vectors and the bundled third-party QR encoder are reused.

## Problem and audience

A payment request is more than an address. Manual address entry, decimal rounding, network confusion and memo encoding can create costly mistakes. Developers, student clubs and small merchants need a repeatable way to produce machine-readable Zcash payment requests and inspect links before handing them to wallets.

ZecLink Studio helps users **create, validate, inspect and export** ZIP 321 requests locally. It is deliberately not a wallet or an exchange. It does not hold funds.

## What works now

- Build a ZIP 321 URI from a mainnet or testnet recipient, optional amount, label, UTF-8 memo and wallet message.
- Parse and inspect incoming requests, including up to five indexed recipients, exact amounts and memo encoding.
- Decode Base58Check transparent addresses, Bech32 Sapling addresses, and Bech32m revision-0 Unified Addresses. Unified Address parsing includes inverse F4Jumble, HRP padding and CompactSize receiver parsing.
- Enforce expected network; detect mixed-network batches; reject malformed input, invalid checksums, duplicate parameters, unknown required parameters and invalid memo/amount encodings.
- Optional shielded-only guard rejects addresses with transparent receivers, including Unified Addresses that contain a transparent fallback. This is a tool policy, not a consensus requirement.
- Display exact ZEC totals using integer zatoshis (1 ZEC = 100,000,000 zatoshis).
- Export browser-generated QR code as PNG or copy the URI. Includes a real QR matrix encoder, not a placeholder.
- Reusable Python library, local JSON API and CLI use the same validation engine.

## Quick start

**Prerequisites:** Python 3.10+ and a modern web browser; Windows, macOS or Linux. No pip dependencies, API keys, Docker, database or internet connection are needed to run the core application. Node.js is optional for the QR unit check.

Open the extracted project folder in VS Code, then a terminal in that folder.

```bash
python app.py
```

On Windows, if `python` is unavailable but the Python launcher is installed:

```powershell
py app.py
```

Open **http://127.0.0.1:8765** in your browser. Stop with Ctrl+C. If the port is busy, run `python app.py --port 8766` and open http://127.0.0.1:8766.

### Core use case

1. Open **Create request** and click **Load demo**. The bundled sample comes from the ZIP 321 specification; never pay that public example address.
2. The sample creates a 0.025 TAZ testnet request with the memo REF-2026-001 and label Campus workshop.
3. Review the payment total, recipient type, network, encoded memo, QR and warnings.
4. Copy the URI, open **Inspect link**, paste it and click **Inspect request**. The parsed details must match.
5. Try changing the expected network to mainnet and re-inspect: the app rejects the request.
6. To demonstrate with a real compatible testnet wallet, replace the example with your own testnet receive address, generate a link, and scan it in a wallet that supports ZIP 321. Review all recipients and amounts; no payment is necessary. Wallet support varies. Never use the supplied public address for payment.

### CLI

```bash
python cli.py build ztestsapling10yy2ex5dcqkclhc7z7yrnjq2z6feyjad56ptwlfgmy77dmaqqrl9gyhprdx59qgmsnyfska2kez --amount 0.025 --memo REF-2026-001 --network testnet
```

The CLI prints JSON containing the URI and interpreted details. To inspect a link, quote the entire URI:

```bash
python cli.py inspect "zcash:ztestsapling10yy2ex5dcqkclhc7z7yrnjq2z6feyjad56ptwlfgmy77dmaqqrl9gyhprdx59qgmsnyfska2kez?amount=1&memo=VGhpcyBpcyBhIHNpbXBsZSBtZW1vLg" --network testnet
```

CLI arguments may remain in shell history; do not enter sensitive content.

### API example

The local HTTP API uses JSON. No external service is used.

```text
POST http://127.0.0.1:8765/api/build
Content-Type: application/json

{
  "network": "testnet",
  "shielded_only": true,
  "payments": [
    {
      "address": "ztestsapling10yy2ex5dcqkclhc7z7yrnjq2z6feyjad56ptwlfgmy77dmaqqrl9gyhprdx59qgmsnyfska2kez",
      "amount": "0.025",
      "label": "Campus workshop",
      "memo": "REF-2026-001"
    }
  ]
}
```

- `POST /api/build` → URI, parsed payments, total, network, warnings
- `POST /api/inspect` with `{"uri":"zcash:…","network":"auto","shielded_only":false}` → interpreted URI
- `POST /api/address` with `{"address":"…"}` → receiver type, network and privacy properties
- Invalid requests return HTTP 400 with a clear validation error.

## Architecture

```text
Web UI (HTML/CSS/JS) ── localhost JSON ── app.py
     │                                     │
     ├─ bundled QR encoder                 ▼
     │                              zeclink.py
     └─ PNG / URI export            ├─ checksums & UA decoding
                                    ├─ exact amount / memo
     CLI (cli.py) ──────────────────└─ URI build & inspect
```

- `zeclink.py`: protocol logic; Python standard library.
- `app.py`: restricted localhost HTTP server, explicit static-file routing, JSON endpoints, no request-body logging.
- `cli.py`: terminal interface to the protocol library.
- `static/`: responsive browser interface and vendor QR encoder.
- `tests/`: protocol, HTTP and QR tests.
- `SUBMISSION.md`: walkthrough, demo script and checklist.

## Zcash integration and guarantees

This project implements the actual payment-request format specified by [ZIP 321](https://zips.z.cash/zip-0321), the address encoding rules in [ZIP 316](https://zips.z.cash/zip-0316), and conventional Sapling/transparent checksums. It uses published example strings as regression fixtures. It can operate with mainnet or testnet addresses; sample requests are testnet examples, not transactions. **No node, wallet, funds, chain lookup or transaction simulation is used.**

Zcash provides the address formats, payment-request interoperability standard and shielded transaction capabilities. Only a wallet constructing an actual shielded transaction can provide its on-chain privacy guarantees. ZecLink checks the supplied representation and parses its supported fields; it does not prove wallet ownership, address curve-point validity, payment success, wallet support or identity.

### Privacy and security

- Server binds only to 127.0.0.1, rejects cross-origin API requests and uses a no-store response policy.
- No database, localStorage, analytics, accounts, telemetry or third-party API request.
- No seed phrase, private key, viewing key or signature is requested.
- Inputs travel from the browser to the local Python process, held in memory. Exported PNGs, copied URIs, shell history, screenshots and browser extensions may retain sensitive content.
- QR codes and URI text reveal their embedded address, amount, labels, messages and memo bytes to anyone who sees them. Base64url is encoding, not encryption. A shielded transaction memo is encrypted by the wallet/protocol only when an actual shielded transaction is constructed.
- A transparent address or Unified Address with a transparent receiver can permit visible on-chain details. The default creation guard intentionally rejects these.
- Never trust labels as identity proof. Independently verify recipient and amount in a compatible wallet. Do not share requests containing private information.

## Test and reproduce

From the project folder:

```bash
python -m unittest discover -s tests -v
node tests/test_qr.cjs
```

The Python suite has 25 protocol and HTTP API tests covering published ZIP 321 vectors, mixed-recipient parsing, Unified Address decoding, checksum failure, precision, Unicode memos, network mismatch, memo limits, duplicate and unsupported parameters, and local HTTP security/route behavior. Expected result: all tests pass. The optional QR test uses Node.js to encode the test URI into a QR matrix and verifies its dimensions; add a path argument to export a PGM image.

### Test execution report (December 19, 2026)

- Protocol and HTTP tests: 25/25 passed.
- JavaScript syntax check: passed (`node --check static/app.js`).
- QR encoder test: passed, 57×57 modules; an independent native ZBar decoder decoded the generated matrix to exactly the original ZIP 321 URI.
- Local server/asset delivery: tested successfully through HTTP.
- Full interactive browser smoke test: **not executed successfully** because the Chromium binary was unavailable in the build environment. Manual UI check on participant's machine is required. No real wallet was connected or tested.
- Manual UI verification: load demo, check 0.025 TAZ; export QR and scan using testnet-compatible wallet or QR scanner; copy and inspect URI; change network and verify error; add a second recipient with amount 0.075 (total 0.1 TAZ); test invalid amount and oversized memo; resize window to mobile width.

## Limitations and next steps

- Weekend prototype, not audited. Structural address validation does not verify shielded elliptic-curve point validity or spendability. Wallet must revalidate.
- Supports currently active revision-0 Unified Address HRPs u/utest; draft ZIP 316 revision-2 formats are not implemented. Unknown receiver codes can be displayed but are not interpreted.
- Supports native ZEC/TAZ, not custom assets or unknown required ZIP 321 parameters. Up to five recipients, URI max 8,192 characters, address length bounded, memo max 512 UTF-8 bytes in builder; opaque binary memo can be inspected. QR capacity can be smaller than URI limit; in that case the URI copy remains available.
- This parser intentionally rejects certain otherwise possible ZIP 321 requests beyond its bounded scope. It is not a full protocol-conformance claim.
- Does not construct, sign, broadcast, confirm or track a transaction; does not monitor payment status or perform exchange-rate conversion. No testnet funds needed.
- Wallet compatibility varies, especially for indexed multi-recipient requests. Test with your exact wallet version before using.
- Local prototype only; not intended to be made publicly accessible without separate security design, authentication and deployment review.

## Attribution and references

- Zcash Build Weekend Participant & AI Builder Guide: https://hackmd.io/@zec/zbwmd
- Official event: https://buildz.cash
- ZIP 321 Payment Request URIs: https://zips.z.cash/zip-0321 (MIT; sample addresses and example request fixtures)
- ZIP 316 Unified Addresses and Unified Viewing Keys: https://zips.z.cash/zip-0316 (MIT; F4Jumble and receiver encoding)
- Unified Address test string published in the Zcash community forum: https://forum.zcashcommunity.com/t/nu5-halo-arc-faq/41487 (public sample used only for structural validation; do not send funds)
- QRCode for JavaScript by Kazuhiko Arase (MIT), Node adaptation bundled with qrcode-terminal v0.12.0: https://github.com/gtanner/qrcode-terminal; source and license notices included. The browser wrapper loads original CommonJS QR modules; the core works on ASCII ZIP 321 URI strings.
- Python standard library and browser APIs. No external runtime package installations.

## Submitted version and demo

- Version: 1.0.0. After reviewing the final files, push the exact Git version to your GitHub repository and submit the full output of `git rev-parse HEAD`.
- Repository URL: **pending participant publication**.
- Demo video URL: **pending participant recording and Telegram posting**.
- App URL: http://127.0.0.1:8765 (local only; run the server).
- Not yet officially registered or submitted by this project build. See SUBMISSION.md.

