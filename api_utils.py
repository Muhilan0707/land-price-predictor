import requests
import re
import time
from geopy.distance import geodesic

def extract_location(text):
    import re

    text = text.lower()

    # remove numbers and keywords
    text = re.sub(r'\d+', '', text)

    keywords = [
        "bhk",
        "near",
        "school",
        "hospital",
        "under",
        "budget",
        "sqft",
        "square",
        "feet"
    ]

    for word in keywords:
        text = text.replace(word, "")

    text = text.strip()

    words = text.split()

    # take last meaningful word as location
    if words:
        location = words[-1]
        return location.title()

    return "Adyar"

def extract_bedrooms(text):
    match = re.search(r"(\d+)\s*bhk", text.lower())
    return int(match.group(1)) if match else 2

def extract_area(text):
    match = re.search(r"(\d+)\s*(sqft|sq ft|square feet)", text.lower())
    return int(match.group(1)) if match else 1200

def extract_land_type(text):
    text = text.lower()
    if "commercial" in text:
        return "commercial"
    return "residential"

def extract_budget(text):
    text = text.lower()

    crore = re.search(r"(\d+(\.\d+)?)\s*(cr|crore)", text)
    if crore:
        return float(crore.group(1)) * 10000000

    lakh = re.search(r"(\d+(\.\d+)?)\s*(lakh|lakhs|l)", text)
    if lakh:
        return float(lakh.group(1)) * 100000

    return None

def safe_get_json(url, method="get", **kwargs):
    try:
        if method == "post":
            res = requests.post(url, **kwargs, timeout=8)
        else:
            res = requests.get(url, **kwargs, timeout=8)

        if res.status_code != 200:
            return None

        return res.json()
    except:
        return None

def get_coordinates(place):
    url = "https://nominatim.openstreetmap.org/search"

    data = safe_get_json(
        url,
        params={"q": place, "format": "json"},
        headers={"User-Agent": "land-price-app"}
    )

    if not data:
        return 13.0827, 80.2707

    return float(data[0]["lat"]), float(data[0]["lon"])

def get_places(lat, lon, tag):
    url = "https://overpass.kumi.systems/api/interpreter"

    query = f"""
    [out:json];
    node["amenity"="{tag}"](around:3000,{lat},{lon});
    out;
    """

    data = safe_get_json(
        url,
        method="post",
        data=query,
        headers={"User-Agent": "land-price-app"}
    )

    if not data:
        return []

    return [(el["lat"], el["lon"]) for el in data.get("elements", [])]

def nearest_distance(user_loc, places):
    if not places:
        return 1000
    return min(geodesic(user_loc, p).meters for p in places)

def process_input(text):
    location = extract_location(text)
    bedrooms = extract_bedrooms(text)
    area_sqft = extract_area(text)
    land_type = extract_land_type(text)
    budget = extract_budget(text)

    lat, lon = get_coordinates(location + " Chennai")
    user_loc = (lat, lon)

    time.sleep(0.5)

    schools = get_places(lat, lon, "school")
    hospitals = get_places(lat, lon, "hospital")

    distance_school = nearest_distance(user_loc, schools)
    distance_hospital = nearest_distance(user_loc, hospitals)

    return {
        "location": location,
        "area_sqft": area_sqft,
        "bedrooms": bedrooms,
        "land_type": land_type,
        "distance_school": distance_school,
        "distance_hospital": distance_hospital,
        "lat": lat,
        "lon": lon,
        "budget": budget
    }