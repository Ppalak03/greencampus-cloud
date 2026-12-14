import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Debug mode is on for local work and always off in production
    app.run(debug=os.environ.get("FLASK_ENV", "").lower() != "production")