# Likely objections and short replies

Prepared answers for comments on HN, Reddit, Product Hunt, dev.to, and
AlternativeTo. Keep replies short, factual, and link to the code or docs when
it helps. Edit the wording to fit the question; do not paste the same text
twice in one thread.

## Privacy and network

**«You say local, but the app uses the network. Is it really local?»**

> The data is processed on your machine and stays there unless you export it or
> send it to an external destination you configure. On start the app makes no
> network connections: fonts are bundled in the package, and the version check
> only runs when you press **Check for updates** in the footer. There is no
> telemetry and no account.
>
> Full list with the code paths: `docs/REFERENCIA_TECNICA.md` (section
> «Privacidad y conexiones de red»). Source files:
> `templates/index.html`, `static/fonts/`, `static/js/app.js`, `app.py`
> (`/version/check`), `updater.py`.

**«Can I use it offline?»**

> Yes, for local files. Fonts are in the package, and the manual update check
> reports that it could not check if there is no network. The app does not
> require an account or a login. Optional connectors (PostgreSQL, S3,
> BigQuery) need a network connection to the server you configure.

**«Does it send my data anywhere without asking?»**

> No. The app makes no automatic network requests. The manual update check is
> an HTTP GET to GitHub with a `CatFlip/<version>` user agent, only when you
> press the button. Exporting to PostgreSQL, S3, or BigQuery only happens when
> you fill in the connection form and press the export button. The Snowflake
> and Webhook connectors in the UI are a demo: they simulate the send and make
> no network requests.

**«Why does a desktop app connect to Google Fonts?»**

> It no longer does. Plus Jakarta Sans, Space Mono, and JetBrains Mono are
> bundled in `static/fonts/` with their OFL licenses, so the UI loads no
> external fonts.

**«Why does it check GitHub on start?»**

> It does not check on start. The footer button **Check for updates** calls
> `/version/check`, which requests
> `api.github.com/repos/lpardo303/Cat_flip/releases/latest`, caches the result
> for an hour, and times out after 4 seconds. Only the version notice uses it;
> no dataset leaves the machine.

**«Can I block the update check?»**

> There is nothing to block on start: the check only runs when you press
> **Check for updates**. If you never press it, the app makes no network
> requests. Offline, the manual check reports that it could not check.

## Compared with Power Query

**«How is this different from Power Query?»**

> Power Query is Microsoft's data transformation engine inside Excel, Power BI,
> and related products. It writes M and runs inside those products. Cat_flip is
> an independent desktop app for Linux and Windows, and it writes Python with
> pandas instead of M. You get a script you can keep, read, and run in a
> notebook, a cron job, or CI. It is not an add-in for Excel or Power BI.

**«Is it a drop-in replacement for Power Query?»**

> No. It covers common cleaning steps (trim, drop nulls, duplicates, change
> type, filter, sort, group, pivot, unpivot, merge, regex mask, concatenate,
> outliers, sampling, and more: 25 operations). Power Query has connectors and
> features it does not have. The target user is someone who wants Power Query's
> visual workflow on Linux or Windows and wants the pandas code in the end.

**«Are you affiliated with Microsoft?»**

> No. Cat_flip is an independent open-source project. «Power Query» is used
> only to describe the kind of workflow the app offers.

**«Does it integrate with Excel or Power BI?»**

> No. It reads CSV, TSV, XLSX, XLS, XLSB, ODS, Parquet, and JSON files, and
> exports CSV, Excel XLSX, Parquet, JSON Records, or a SQL script. It does not
> write M, and it does not connect to Power BI.

## Compared with OpenRefine

**«Why not use OpenRefine?»**

> OpenRefine is a mature open-source data cleaning tool with strong facets,
> clustering, and data reconciliation. Cat_flip has a different goal: you build
> a pipeline of table operations and get the matching pandas code, a `.py`
> script you can run elsewhere. If you need reconciliation against external
> datasets, OpenRefine is the better tool. The two can be used together.

**«Does Cat_flip reconcile or match external data like OpenRefine?»**

> No. Cat_flip focuses on cleaning and transforming tabular data and on
> generating pandas code. It has no reconciliation service.

**«OpenRefine runs in Java and has years of history. Why a new tool?»**

> Cat_flip targets a specific gap: a visual ETL tool that outputs Python
> code and runs from a small Python package on Linux and Windows. It is young,
> so feedback on missing operations and formats is useful.

## License and trust

**«Is it really free? What is the catch?»**

> Cat_flip is MIT-licensed. There is no paid tier, no account, and no
> telemetry. Ko-fi and GitHub Sponsors links in the README and the app footer
> are optional donations; they do not unlock anything. The full license text is
> in `LICENSE`.

**«How do I know the code is safe?»**

> The source is on GitHub under the MIT license. You can read the network
> calls and run the test suite with `pytest`. Releases include `.asc`
> signatures and `SHA256SUMS` files; verify them before installing. You can
> also run Cat_flip from source with Python 3.10+ and
> `pip install -r requirements.txt`.

**«Why should I trust a signed release from a single maintainer?»**

> Do not trust it blindly: verify the SHA-256 checksum and GPG signature, or
> run it from source. The packages are built in CI, and the release page
> lists the checksums for each asset. The demo connectors make no requests,
> and every network connection is documented in
> `docs/REFERENCIA_TECNICA.md`.

**«Do contributors keep their rights? Is there a CLA?»**

> There is no separate CLA. `CONTRIBUTING.md` says that contributions are
> distributed under the project's MIT license.

**«What about the optional connector libraries?»**

> PostgreSQL, S3, and BigQuery connectors need extra Python packages
> (`requirements-connectors.txt`, including `psycopg`, `boto3`, and
> `google-cloud-bigquery`). They are optional and keep their own licenses.
> The app runs without them; the connector tells you how to install the driver.
