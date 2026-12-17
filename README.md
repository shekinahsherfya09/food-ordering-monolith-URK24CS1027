
# Food Ordering and Delivery Application

## Project Description

This project is a monolithic Food Ordering and Delivery Application developed using Python Flask and SQLite.

The application combines user management, restaurant details, menu browsing, cart management, order placement, demonstration payment and order tracking in a single Flask application.

## Features

- User registration and login
- Restaurant listing
- Menu browsing
- Add items to cart
- Update and remove cart items
- Place food orders
- Demonstration payment status
- View order history
- View order details and delivery status

## Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- Git and GitHub
- Render

## Run Locally

1. Create and activate a Python virtual environment.
2. Install the required packages:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Start the application:

   ```bash
   python app.py
   ```

4. Open the application in your browser:

   http://127.0.0.1:5000

## Deployment

The application is intended to be deployed as a Render Web Service using:

Build Command:
```bash
pip install -r requirements.txt
```

Start Command:
```bash
gunicorn app:app
```

## Database

SQLite is used to store user information, restaurants, menu items and order details.

## Note

Payment functionality is provided for demonstration purposes only. No real payment transaction is processed.
