# WHAT: Recipe to build a container image that runs the AnnoTrack API.
# WHY:  The same image runs on your Mac, in CI and on AWS, so "works on my machine" goes away.

FROM python:3.14-slim

WORKDIR /app

# install dependencies first, so Docker can cache this layer between builds
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_APP=run.py
EXPOSE 5000

# apply migrations, then start a production server (not "flask run")
CMD ["sh", "-c", "flask db upgrade && gunicorn --bind 0.0.0.0:5000 --workers 2 run:app"]
