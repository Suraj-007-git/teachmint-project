import requests
import threading
import time

BASE_URL = "http://localhost:8001/api"

def create_event():
    response = requests.post(f"{BASE_URL}/events/", json={
        "name": "High Demand Concert",
        "total_tickets": 10
    })
    if response.status_code == 201:
        print(f"Event created: {response.json()}")
        return response.json()['id']
    else:
        print(f"Failed to create event: {response.text}")
        return None

def book_ticket(event_id, user_id):
    response = requests.post(f"{BASE_URL}/bookings/", json={
        "event": event_id,
        "user_id": user_id,
        "quantity": 1
    })
    print(f"User {user_id}: {response.status_code} - {response.text}")

def run_concurrency_test():
    print("--- Starting Concurrency Test ---")
    event_id = create_event()
    if not event_id:
        return

    threads = []
    # Try to book 20 tickets (only 10 available) with 20 different users
    for i in range(20):
        t = threading.Thread(target=book_ticket, args=(event_id, f"user_{i}"))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()
    
    print("--- Test Finished ---")

if __name__ == "__main__":
    # Wait for server to be ready if running immediately after docker-compose up
    # time.sleep(5) 
    run_concurrency_test()
