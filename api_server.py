"""Gunicorn entry — Auto-slot API.

    gunicorn -b 0.0.0.0:8000 api_server:app
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    # Faqat lokal dev. Prod'da gunicorn ishlatiladi.
    app.run(host="0.0.0.0", port=8000, debug=True)
