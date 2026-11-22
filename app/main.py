from fastapi import FastAPI

app = FastAPI(title="ci-cd-projekt")


@app.get("/health")
def health() -> dict[str, str]:
    """Används av tester nu, och av healthcheck och smoke test i driftsättningen senare."""
    return {"status": "ok"}
