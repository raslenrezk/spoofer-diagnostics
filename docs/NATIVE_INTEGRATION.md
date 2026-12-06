# Native Integration Notes

The native component is intentionally an optional enrichment layer.

- The Python collector remains usable when the DLL is missing or fails to load.
- The bridge validates every top-level and per-volume field before exposing values to the rest of the application.
- The native allocation ownership is explicit: every non-null return pointer is released in a finally block.
- The native schema is versioned so future changes can be rejected safely until the bridge is updated.
- Persistent hardware identifiers are deliberately outside this product's collection contract.
