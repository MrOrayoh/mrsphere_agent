import json
import os
import re
import subprocess
import sys
import time
import urllib.request

# In-memory cache for geolocation to prevent rate limiting public APIs
_LOCATION_CACHE = None
_CACHE_TIMESTAMP = 0
CACHE_DURATION_SECONDS = 300  # 5 minutes cache


def get_wifi_details():
    """
    On Windows, captures current Wi-Fi SSID, BSSID (Access Point MAC),
    signal quality, and radio type via netsh.
    """
    wifi_info = {
        "ssid": "N/A",
        "bssid": "N/A",
        "signal": "N/A",
        "radio_type": "N/A",
        "interface": "Ethernet / Local"
    }

    if sys.platform != "win32":
        return wifi_info

    try:
        output = subprocess.check_output(
            ["netsh", "wlan", "show", "interfaces"],
            stderr=subprocess.STDOUT,
            text=True,
            timeout=3
        )
        for line in output.splitlines():
            line = line.strip()
            if line.startswith("SSID") and not line.startswith("BSSID"):
                parts = line.split(":", 1)
                if len(parts) == 2:
                    wifi_info["ssid"] = parts[1].strip()
            elif line.startswith("BSSID"):
                parts = line.split(":", 1)
                if len(parts) == 2:
                    wifi_info["bssid"] = parts[1].strip()
            elif line.startswith("Signal"):
                parts = line.split(":", 1)
                if len(parts) == 2:
                    wifi_info["signal"] = parts[1].strip()
            elif line.startswith("Radio type"):
                parts = line.split(":", 1)
                if len(parts) == 2:
                    wifi_info["radio_type"] = parts[1].strip()
            elif line.startswith("Name"):
                parts = line.split(":", 1)
                if len(parts) == 2:
                    wifi_info["interface"] = parts[1].strip()
    except Exception:
        pass

    return wifi_info


def get_device_location():
    """
    Resolves the physical geographical location of the host device:
    Latitude, Longitude, City, Region, Country, ISP, and Wi-Fi environment.
    """
    global _LOCATION_CACHE, _CACHE_TIMESTAMP
    now = time.time()

    if _LOCATION_CACHE and (now - _CACHE_TIMESTAMP) < CACHE_DURATION_SECONDS:
        # Refresh dynamic Wi-Fi details even if geo coordinates are cached
        _LOCATION_CACHE["wifi"] = get_wifi_details()
        return _LOCATION_CACHE

    location_data = {
        "latitude": 40.7128,
        "longitude": -74.0060,
        "city": "Unknown City",
        "region": "Unknown Region",
        "country": "Unknown Country",
        "country_code": "US",
        "public_ip": "127.0.0.1",
        "isp": "Local Area Network",
        "org": "Internal Enterprise Network",
        "timezone": "UTC",
        "wifi": get_wifi_details()
    }

    # Attempt public GeoIP lookups with fallback
    geo_services = [
        "https://ipapi.co/json/",
        "http://ip-api.com/json/"
    ]

    for service in geo_services:
        try:
            req = urllib.request.Request(
                service,
                headers={"User-Agent": "MrSphere-Sentinel-EDR/2.5"}
            )
            with urllib.request.urlopen(req, timeout=3) as response:
                if response.status == 200:
                    raw = json.loads(response.read().decode("utf-8"))
                    
                    if "latitude" in raw and "longitude" in raw:
                        # ipapi.co format
                        location_data["latitude"] = float(raw.get("latitude") or 0.0)
                        location_data["longitude"] = float(raw.get("longitude") or 0.0)
                        location_data["city"] = raw.get("city") or "Local"
                        location_data["region"] = raw.get("region") or "Local"
                        location_data["country"] = raw.get("country_name") or "Local"
                        location_data["country_code"] = raw.get("country_code") or "US"
                        location_data["public_ip"] = raw.get("ip") or "127.0.0.1"
                        location_data["isp"] = raw.get("org") or raw.get("isp") or "ISP"
                        location_data["org"] = raw.get("asn") or raw.get("org") or "ASN"
                        location_data["timezone"] = raw.get("timezone") or "UTC"
                        break
                    elif "lat" in raw and "lon" in raw:
                        # ip-api.com format
                        location_data["latitude"] = float(raw.get("lat") or 0.0)
                        location_data["longitude"] = float(raw.get("lon") or 0.0)
                        location_data["city"] = raw.get("city") or "Local"
                        location_data["region"] = raw.get("regionName") or "Local"
                        location_data["country"] = raw.get("country") or "Local"
                        location_data["country_code"] = raw.get("countryCode") or "US"
                        location_data["public_ip"] = raw.get("query") or "127.0.0.1"
                        location_data["isp"] = raw.get("isp") or "ISP"
                        location_data["org"] = raw.get("org") or raw.get("as") or "ASN"
                        location_data["timezone"] = raw.get("timezone") or "UTC"
                        break
        except Exception:
            continue

    _LOCATION_CACHE = location_data
    _CACHE_TIMESTAMP = now
    return location_data
