import requests
import concurrent.futures
import time

BASE_URL = "http://localhost:8000/api"

def create_event(name, total_tickets):
    response = requests.post(f"{BASE_URL}/events/", json={
        "name": name,
        "total_tickets": total_tickets
    })
    return response.json()

def book_ticket(event_id, user_id, quantity):
    response = requests.post(f"{BASE_URL}/bookings/", json={
        "event": event_id,
        "user_id": user_id,
        "quantity": quantity
    })
    return response.status_code, response.json()

def test_concurrency():
    print("--- Starting Concurrency Test ---")
    
    # 1. Create Event with 10 tickets
    event = create_event("Concert", 10)
    event_id = event['id']
    print(f"Created Event: {event['name']} with {event['total_tickets']} tickets")

    # 2. Simulate 20 users trying to book 1 ticket each simultaneously
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futures = []
        for i in range(20):
            user_id = f"user_{i}"
            futures.append(executor.submit(book_ticket, event_id, user_id, 1))

        results = [f.result() for f in futures]

    # 3. Analyze results
    success_count = sum(1 for status, _ in results if status == 201)
    fail_count = sum(1 for status, _ in results if status != 201)

    print(f"Total Requests: 20")
    print(f"Successful Bookings: {success_count}")
    print(f"Failed Bookings: {fail_count}")

    if fail_count > 0:
        print("Sample Failure Response:", [r[1] for r in results if r[0] != 201][0])

    if success_count == 10:
        print("TEST PASSED: Exactly 10 tickets were booked.")
    else:
        print(f"TEST FAILED: Expected 10 bookings, got {success_count}.")

if __name__ == "__main__":
    # Wait for server to be up
    print("Waiting for server to be ready...")
    time.sleep(5) 
    try:
        test_concurrency()
    except Exception as e:
        print(f"Test failed with exception: {e}")
