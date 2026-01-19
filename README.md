# Ticket Booking System

A Django-based ticket booking system with race condition handling.

## Prerequisites

- Docker and Docker Compose

## How to Run

1.  **Start the Application:**
    ```bash
    docker-compose up --build
    ```
    The application will be available at [http://localhost:8001](http://localhost:8001).

2.  **Stop the Application:**
    ```bash
    docker-compose down
    ```

## API Endpoints

### 1. Initialize Event
Create a new event with a specific number of tickets.

**URL:** `/api/events/`
**Method:** `POST`
**Body:**
```json
{
    "name": "Concert 2024",
    "total_tickets": 100
}
```

### 2. Book Ticket
Book tickets for an event.
*Constraint:* Max 2 tickets per user per event.

**URL:** `/api/bookings/`
**Method:** `POST`
**Body:**
```json
{
    "event": 1,
    "user_id": "user_123",
    "quantity": 2
}
```

### 3. Cancel Ticket
Cancel an existing booking.

**URL:** `/api/bookings/<booking_id>/cancel/`
**Method:** `POST`


### 4. View sql databse 
docker exec -it teachmint_assignment-db-1 mysql -u django_user -p