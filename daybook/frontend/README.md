# Daybook frontend

Everything browser-facing in the Daybook suite, sharing one design system
(warm paper, indigo accent, serif + system-sans type, the enso brand mark).
See [`../README.md`](../README.md) for the design tokens and rationale.

```
frontend/
├── journal/
│   └── index.html      # the Daybook journal/trades/habits app — static,
│                          self-contained, localStorage only, no backend
├── dashboard/
│   ├── templates/        # Jinja2 templates rendered by ../backend/app.py
│   └── static/
│       └── styles.css     # dashboard-specific styles, same design tokens
├── assets/
│   └── logo.svg            # shared enso mark (fixed indigo, for use outside
│                              the themed pages)
└── docs/
    └── wireframes.html       # low-fi layout reference for the journal app's
                                 four screens
```

`journal/index.html` needs nothing to run — open it directly or serve the
folder statically. `dashboard/` is templates only; it has no server of its
own and is rendered by the FastAPI app in
[`../backend`](../backend).
