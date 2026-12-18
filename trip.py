"""Usage: python trip.py TRAIN1 DATE1 TRAIN2 DATE2 STATION
DATE is the day the train leaves its FIRST station (YYYY-MM-DD)."""
import sys
from urllib.error import HTTPError, URLError

from logic import check_connection, find_stop
from railradar import get


def main():
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    train1, date1, train2, date2, station = sys.argv[1:]
    station = station.upper()
    try:
        first = get(f"/trains/{train1}/live?date={date1}")
        second = get(f"/trains/{train2}/live?date={date2}")
        result = check_connection(first["route"], second["route"], station)
    except HTTPError as error:
        sys.exit(f"Train service error {error.code}. Check the train number and date.")
    except URLError:
        sys.exit("Could not reach the train service. Check your internet.")
    except ValueError as error:
        sys.exit(str(error))

    label = "Estimated" if result["estimate"] else "Confirmed"
    print(f"\n{result['status']}  ({label})")
    print(f"Time to change at {station}: {result['spare_minutes']} minutes")
    for number, train, key, word in ((train1, first, "arrive", "arrives"),
                                     (train2, second, "depart", "leaves")):
        platform = find_stop(train["route"], station).get("platform", "not known")
        print(f"{number} {word} {result[key][:16].replace('T', ' ')}, platform {platform}")
    print(f"Data last updated: {first.get('lastUpdatedAt', 'not known')}")


if __name__ == "__main__":
    main()
