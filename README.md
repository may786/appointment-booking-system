# Slotwise — appointment booking

Python 3.11+ standard-library web server, SQLite persistence and a responsive browser interface. Two fictional rooms, three services with variable durations, UTC availability, atomic overlap prevention, confirmation and cancellation using a random secret whose hash is stored in the database.

## Run
```sh
python server.py
python -m unittest discover -s tests -v
```
Open http://127.0.0.1:8081. Choose a day within the next 60 days. All scheduling is in UTC; demo business hours are 09:00–17:00. The server is local and single-threaded; SQLite write transactions also serialize competing reservations.

Endpoints: GET /api/options, GET /api/availability?resource=R1&service=review&day=YYYY-MM-DD, POST /api/bookings (resource, service, start, customer), POST /api/cancel (id, token).

No payments, email delivery, account system, local timezone calendar or production deployment. Only use fictional customer data. AI-assisted original portfolio starter.
