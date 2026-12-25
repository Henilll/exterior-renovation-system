# Workflow

```mermaid
flowchart TD
  A[Register or open demo] --> B[Create project]
  B --> C[Upload original photo]
  C --> D[Draw polygons or request local SAM masks]
  D --> E[Confirm labels and assign finishes]
  E --> F[Generate simulation or AI edit]
  F --> G[Compare versions and select final]
  E --> H[Enter dimensions or planar reference]
  H --> I[Calculate quantities and costs]
  I --> J[Adjust rates, waste and taxes]
  J --> K[Download PDF]
```

You can save drafts at any stage. AI masks have no architectural meaning until a user labels and confirms them. Simulation changes selected pixels using luminance and optional texture; it is not a photorealistic AI edit.
