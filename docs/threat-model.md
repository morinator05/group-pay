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

    G1 <-->|"change own spendings,<br/>read all of group 1"| API
    G2 <-->|"change own spendings,<br/>read all of group 2"| API
    API -.->|"403 error when asking<br/>for group 1 data"| G2
    X -->|"any request for data"| API
    API -.->|"401 error, no data"| X

    API <--> DB
    API <--> F

    classDef group1 fill:#cfe2ff,stroke:#0d6efd,color:#000
    classDef group2 fill:#ffe5b4,stroke:#e67700,color:#000
    classDef denied fill:#f8d7da,stroke:#dc3545,color:#000
    class A1,A2,A3,A4 group1
    class B1,B2 group2
    class X denied
    style G1 fill:#eef5ff,stroke:#0d6efd,color:#000
    style G2 fill:#fff6e5,stroke:#e67700,color:#000
```
