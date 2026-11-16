"""
CampusRecover - Application Entry Point
Run this script to start the local Flask development server.
"""

from backend import create_app

app = create_app()

if __name__ == "__main__":
    # Runs the Flask server on local port 5000 with debug mode enabled
    app.run(host="127.0.0.1", port=5000, debug=True)
