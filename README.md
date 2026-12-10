# How is the Day Panchang

Panchang and Muhurat API with optional Gradio UI.

## Run locally

1. Create and activate a Python environment.
2. Install dependencies:

   pip install -r requirements.txt

3. Start API:

   python main.py

4. Start Gradio UI in another terminal:

   python gradio_ui.py

## API endpoints

- GET /api/health
- POST /api/panchang
- POST /api/panchang/method2
- POST /api/panchang/method3
- POST /api/muhurat/panchang-snapshot
- POST /api/muhurat/tithi-evaluate
- POST /api/muhurat/nakshatra-evaluate
- POST /api/muhurat/vara-evaluate
- POST /api/muhurat/activity-evaluate

## Render free-tier deployment

This repo includes:

- render.yaml
- Procfile
- requirements.txt

Deploy as a Python Web Service on Render using this repository. Start command is:

uvicorn main:app --host 0.0.0.0 --port $PORT

## Spec and open questions

The rules follow the course notes "Panchang and Muhurat.docx". Where the notes are unclear, the choice the engine makes is listed in [DOC_CLARIFICATIONS.md](DOC_CLARIFICATIONS.md) for the author to confirm.
