import pandas as pd

def generate_recommendations(model, user_features):
    locations = ["Adyar", "Anna Nagar", "Velachery", "T Nagar", "Tambaram"]
    land_types = ["residential", "commercial"]

    candidates = []

    base_area = user_features["area_sqft"]
    base_bedrooms = user_features["bedrooms"]
    budget = user_features.get("budget")

    for location in locations:
        for land_type in land_types:
            for area_change in [-200, 0, 200, 400]:
                area = max(600, base_area + area_change)

                candidate = {
                    "location": location,
                    "area_sqft": area,
                    "bedrooms": base_bedrooms,
                    "land_type": land_type,
                    "distance_school": user_features["distance_school"],
                    "distance_hospital": user_features["distance_hospital"]
                }

                df = pd.DataFrame([candidate])
                price = float(model.predict(df)[0])

                if budget and price > budget:
                    continue

                score = 0

                if location == user_features["location"]:
                    score += 30

                if land_type == user_features["land_type"]:
                    score += 20

                if price <= (budget or price):
                    score += 30

                if candidate["distance_school"] < 1000:
                    score += 10

                if candidate["distance_hospital"] < 1000:
                    score += 10

                candidates.append({
                    "location": location,
                    "area_sqft": area,
                    "bedrooms": base_bedrooms,
                    "land_type": land_type,
                    "predicted_price": round(price, 2),
                    "score": score
                })

    candidates = sorted(candidates, key=lambda x: (-x["score"], x["predicted_price"]))

    return candidates[:5]