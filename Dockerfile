# Dockerfile for the Shared Expense & Budget Tracker
# Builds a lightweight Python image that runs the Flask app.

FROM python:3.12-slim

# set working directory
WORKDIR /app

# install dependencies first (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# copy the rest of the source code
COPY src/ ./src/
COPY deployment/ ./deployment/

# environment defaults (override at runtime)
ENV FLASK_APP=src/app.py
ENV FLASK_ENV=production
ENV SECRET_KEY=change-me-in-production

# expose Flask default port
EXPOSE 5000

# run the app
CMD ["python", "src/app.py"]
