"""
CampusRecover - Application Entry Point
Run this script to start the local Flask development server.
"""

from backend import create_app

app = create_app()

if __name__ == "__main__":
    # Runs the Flask server on port 5000 accessible on all network interfaces
    app.run(host="0.0.0.0", port=5000, debug=True)
