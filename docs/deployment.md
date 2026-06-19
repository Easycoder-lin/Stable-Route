# Deployment

## Streamlit Community Cloud

1. Push the repository.
2. Set the app entry point to `dashboard/app.py`.
3. Set environment variable `STABLEROUTE_MODE=demo`.
4. Do not add API secrets for the public demo.

## Render

Use the Dockerfile or a Python web service command:

```bash
streamlit run dashboard/app.py --server.port $PORT --server.address 0.0.0.0
```

Set:

```text
STABLEROUTE_MODE=demo
```

## Docker

```bash
docker build -t stable-route-demo .
docker run -p 8501:8501 -e STABLEROUTE_MODE=demo stable-route-demo
```

The image copies sample dashboard data and does not bake secrets.

## Environment Variables

- `STABLEROUTE_MODE`: `demo`, `cached`, or `live`.
- API keys are not required for demo mode.

## Health Check

The Dockerfile uses Streamlit's health endpoint:

```text
/_stcore/health
```

## Updating Processed Data

Run the CLI jobs locally or in a trusted scheduled environment, then rebuild demo data if needed:

```bash
python scripts/run_pipeline.py --offline --calculate-routes
python scripts/build_demand_evidence.py --offline
python scripts/build_dashboard_demo_data.py
```

## Rollback

Set `STABLEROUTE_MODE=demo` to use committed sample data if live or cached processed files are unavailable.
