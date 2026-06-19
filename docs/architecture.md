# StableRoute Architecture

```mermaid
flowchart TD
    A[Public APIs / Official Pages] --> B[Collectors]
    B --> C[Raw Snapshot Storage]
    C --> D[Validation / Normalization]
    D --> E[Processed JSON / CSV]
    E --> F[Route Cost Engine]
    F --> G[Demand Evidence Pipeline]
    G --> H[Markdown Report / CSV / JSON / Charts]
```

## Notes

- Collectors return raw `CollectionResult` objects and do not write arbitrary files.
- Raw snapshots are stored before normalization.
- Source-specific parsing stays inside collector modules.
- Processed output is JSON and CSV where tabular analysis requires it.
- The demand evidence pipeline uses manual public-data imports and existing route outputs; it does not perform uncontrolled scraping.
