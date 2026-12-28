# Threat model

## Data-flow diagram

This shows the planned design with trust mode off. The current code does not enforce all of it yet.

```mermaid
flowchart LR
    subgraph G1["Group 1"]
        A1["Client 1"]
        A2["Client 2"]
        A3["Client 3"]
        A4["Client 4"]
    end

    subgraph G2["Group 2"]
        B1["Client 5"]
        B2["Client 6"]
    end

    X["Client 7<br/>not logged in"]

    API["GroupPay API"]

    subgraph S["Storage"]
        DB[("Database<br/>SQLite")]
        F[("Files<br/>receipt screenshots,<br/>profile pictures")]
    end

    FX["Currency service"]
    WH["Webhook receiver<br/>URL chosen by the user"]

    G1 <-->|"TB1: change own spendings,<br/>read all of group 1"| API
    G2 <-->|"TB1: change own spendings,<br/>read all of group 2"| API
    API -.->|"403 error when asking<br/>for group 1 data"| G2
    X -->|"TB1: any request for data"| API
    API -.->|"401 error, no data"| X

    API <-->|"TB2"| DB
    API <-->|"TB3"| F
    API <-->|"TB4: exchange rates"| FX
    API -->|"TB5: settlement info"| WH
```

## Trust boundaries

- **TB1 client ↔ API:** Everything a client sends is untrusted.
- **TB2 API ↔ database:** User input must not become SQL.
- **TB3 API ↔ files:** Uploaded files and their names are untrusted.
- **TB4 API ↔ currency service:** The exchange rate comes from outside and changes amounts.
- **TB5 API → webhook receiver:** The user chooses where the API sends data.

## Threats

The requirements are in [SECURITY.md](../SECURITY.md).

| ID | Threat | Where | Response and reason | Requirement |
|---|---|---|---|---|
| T-01 | Someone who is not logged in adds a spending to a group. | TB1 | **Mitigate:** require a login, because fake spendings change who owes what. | R-01, R-03 |
| T-02 | A user settles in the name of someone else and changes their balance. | TB1 | **Mitigate:** take the payer from the login, not from the request. | R-01 |
| T-03 | A member of group 2 reads spendings, balances or receipts of group 1. | TB1 | **Mitigate:** check the membership on every request, because group data is private. | R-07 |
| T-04 | An attacker guesses passwords or finds out which accounts exist. | TB1 | **Mitigate:** limit failed logins and always give the same answer. | R-04, R-05 |
| T-05 | SQL in the login fields logs an attacker in without a password. | TB2 | **Mitigate:** use parameterized queries, because one input could open every account. | R-09 |
| T-06 | A file name with `../` writes a receipt outside the upload folder. | TB3 | **Mitigate:** the server chooses the file name and only accepts images. | R-08 |
| T-07 | An imported report runs code on the server (pickle). | TB1 | **Eliminate:** stop using pickle and import JSON, because pickle can't be made safe. | R-09 |
| T-08 | A webhook URL makes the API call internal addresses. | TB5 | **Mitigate:** only allow public HTTPS addresses. | R-10 |
| T-09 | The currency service sends a wrong exchange rate. | TB4 | **Accept:** we can't check every rate, and members can see and correct a wrong amount. | None |
| T-10 | With trust mode on, a member changes the spendings of others. | TB1 | **Accept:** the group chose this so that one device is enough. | R-02 |
| T-11 | Anyone can read the passwords and keys in the public repository and, for example, create their own login tokens. | GitHub | **Mitigate:** move them to `.env`, which is not committed, and replace the old ones, because they stay visible in the Git history. | R-11 |
