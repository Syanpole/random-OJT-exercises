import csv
import math


def get_station_data(filename: str):
    stations = {}

    with open(filename, encoding="utf-8") as file:
        reader = csv.DictReader(file, delimiter=";")
        for row in reader:
            name = row["name"]
            longitude = float(row["Longitude"])
            latitude = float(row["Latitude"])
            stations[name] = (longitude, latitude)

    return stations


def distance(stations: dict, station1: str, station2: str):
    longitude1, latitude1 = stations[station1]
    longitude2, latitude2 = stations[station2]

    x_km = (longitude1 - longitude2) * 55.26
    y_km = (latitude1 - latitude2) * 111.2
    return math.sqrt(x_km**2 + y_km**2)


def greatest_distance(stations: dict):
    station_names = list(stations.keys())

    if len(station_names) < 2:
        raise ValueError("At least two stations are required")

    best_station1 = station_names[0]
    best_station2 = station_names[1]
    best_distance = distance(stations, best_station1, best_station2)

    for i in range(len(station_names)):
        for j in range(i + 1, len(station_names)):
            station1 = station_names[i]
            station2 = station_names[j]
            current_distance = distance(stations, station1, station2)
            if current_distance > best_distance:
                best_station1 = station1
                best_station2 = station2
                best_distance = current_distance

    return best_station1, best_station2, best_distance
