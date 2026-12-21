
# Python Cloud Deployment Project

## Overview
A containerized Python Flask API deployed using Docker,
Docker Compose, Nginx, and PostgreSQL.

## Architecture
- Python Flask API
- PostgreSQL Database
- Nginx Reverse Proxy
- Docker Containers
- Docker Network
- Persistent Docker Volume

## Technologies
- Python
- Linux
- Docker
- Docker Compose
- PostgreSQL
- Nginx
- Git & GitHub

## How to Run

1. Clone the repository.
2. Create a .env file based on .env.example.
3. Run:

docker compose up --build -d

## API Endpoints

GET /health
GET /visits
POST /visits

## Stop the project

docker compose down

## Author
Cloud Engineering Portfolio Project
