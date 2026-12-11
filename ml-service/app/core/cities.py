CITIES = {
    "Delhi": {
        "latitude": 28.6139,
        "longitude": 77.2090,
    },
    "Mumbai": {
        "latitude": 19.0760,
        "longitude": 72.8777,
    },
    "Kolkata": {
        "latitude": 22.5726,
        "longitude": 88.3639,
    },
    "Bengaluru": {
        "latitude": 12.9716,
        "longitude": 77.5946,
    },
    "Chennai": {
        "latitude": 13.0827,
        "longitude": 80.2707,
    },
    "Hyderabad": {
        "latitude": 17.3850,
        "longitude": 78.4867,
    },
}

STATION_COORDINATES = {
    "Ballygunge, Kolkata - WBPCB": {
        "latitude": 22.5239,
        "longitude": 88.3652,
        "city": "Kolkata",
    },
    "Bidhannagar, Kolkata - WBPCB": {
        "latitude": 22.5778,
        "longitude": 88.4173,
        "city": "Kolkata",
    },
    "Fort William, Kolkata - WBPCB": {
        "latitude": 22.5534,
        "longitude": 88.3392,
        "city": "Kolkata",
    },
    "Jadavpur, Kolkata - WBPCB": {
        "latitude": 22.4996,
        "longitude": 88.3718,
        "city": "Kolkata",
    },
    "Rabindra Sarobar, Kolkata - WBPCB": {
        "latitude": 22.5117,
        "longitude": 88.3496,
        "city": "Kolkata",
    },
    "Victoria, Kolkata - WBPCB": {
        "latitude": 22.5448,
        "longitude": 88.3426,
        "city": "Kolkata",
    },
    **{
        name: {**coords, "city": name}
        for name, coords in CITIES.items()
    },
}
