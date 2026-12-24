
import requests
import os
from dotenv import load_dotenv

load_dotenv()
# Public OpenStreetMap Overpass endpoint; no API key is required.
OVERPASS_URL = os.getenv("OVERPASS_URL", "https://overpass-api.de/api/interpreter")


NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"




def search_location(location):
    """Search for a location and return its coordinates."""

    params = {
        "q": location,
        "format": "json",
        "limit": 1
    }

    headers = {
        "User-Agent": "EstateAI/1.0 (real-estate-learning-project)"
    }

    response = requests.get(
        NOMINATIM_URL,
        params=params,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    try:
        results = response.json()
    except ValueError:
        raise RuntimeError(
            "Location service did not return valid JSON."
        )

    if not results:
        return {"error": "Location not found"}

    return {
        "name": results[0]["display_name"],
        "latitude": float(results[0]["lat"]),
        "longitude": float(results[0]["lon"])
    }



def find_nearby_places(latitude, longitude, radius=2000):
    """Find nearby hospitals, schools and other facilities."""

    query = f"""
    [out:json][timeout:25];
    (
      node["amenity"~"hospital|school|college|university|clinic|pharmacy|bank|restaurant|cafe|marketplace|bus_station"]
        (around:{radius},{latitude},{longitude});
      way["amenity"~"hospital|school|college|university|clinic|pharmacy|bank|restaurant|cafe|marketplace|bus_station"]
        (around:{radius},{latitude},{longitude});
      node["shop"~"supermarket|convenience"]
        (around:{radius},{latitude},{longitude});
      way["shop"~"supermarket|convenience"]
        (around:{radius},{latitude},{longitude});
      node["railway"="station"]
        (around:{radius},{latitude},{longitude});
    );
    out center tags;
    """

    headers = {
        "User-Agent": "EstateAI/1.0 (real-estate-learning-project)",
        "Accept": "application/json"
    }

    try:
        response = requests.post(
            OVERPASS_URL,
            data={"data": query},
            headers=headers,
            timeout=60
        )

        print("HTTP Status:", response.status_code)
        print("Content-Type:", response.headers.get("Content-Type"))

        if response.status_code != 200:
            print("Server message:", response.text[:500])
            raise RuntimeError(
                f"Overpass request failed: HTTP {response.status_code}"
            )

        try:
            result = response.json()
        except ValueError:
            print("Server response:", response.text[:500])
            raise RuntimeError(
                "Overpass returned an invalid JSON response."
            )

        places = []

        for item in result.get("elements", []):
            tags = item.get("tags", {})
            center = item.get("center", {})

            places.append({
                "name": tags.get("name", "Unnamed place"),
                "category": tags.get(
                    "amenity",
                    tags.get("shop", tags.get("railway", "other"))
                ),
                "latitude": item.get("lat", center.get("lat")),
                "longitude": item.get("lon", center.get("lon"))
            })

        return places

    except requests.RequestException as error:
        raise RuntimeError(
            f"Could not connect to Overpass server: {error}"
        ) from error



if __name__ == "__main__":

    print("Searching for Kukatpally...")

    location = search_location(
        "Kukatpally, Hyderabad, India"
    )

    print("\nLOCATION DETAILS:")
    print(location)

    if "latitude" in location:

        print("\nSearching nearby places...")

        places = find_nearby_places(
            location["latitude"],
            location["longitude"],
            radius=2000
        )

        print("\nNEARBY PLACES:")

        if places:
            for index, place in enumerate(places[:10], start=1):
                print(f"\n{index}. {place}")
        else:
            print("No nearby places found.")

    else:
        print("Could not find the requested location.")
