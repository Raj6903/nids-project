# Architecture
```mermaid
flowchart LR
  U[User] --> R[React dashboard]
  R <--> A[FastAPI]
  A --> P[PCAP parser] --> E[Rule engine]
  A --> M[ML model]
  A <--> D[(SQLite)]
  E --> A
```

# Database ER diagram
```mermaid
erDiagram
  analysis_sessions ||--o{ traffic_records : contains
  analysis_sessions ||--o{ alerts : raises
  analysis_sessions ||--o{ flow_predictions : produces
  analysis_sessions {
    int id PK
    string source_type
    string input_name
    datetime start_time
    int total_records
  }
  traffic_records {
    int id PK
    int session_id FK
    datetime timestamp
    string source_ip
    string destination_ip
    string protocol
    int source_port
    int destination_port
    int packet_length
    string tcp_flags
  }
  alerts {
    int id PK
    int session_id FK
    string alert_type
    string source_ip
    string destination_ip
    string severity
    string reason
    datetime event_time
    string status
  }
  flow_predictions {
    int id PK
    int session_id FK
    string predicted
    string actual
  }
```

# Data flow diagram
```mermaid
flowchart TD
  U[User] -->|PCAP file| P1(Parse packets)
  P1 --> D1[(Traffic records)]
  P1 --> P2(Apply rules) --> D2[(Alerts)]
  U -->|Flow CSV| P3(Classify flows) --> D3[(Predictions)]
  D2 --> P4(Display and export) --> U
```