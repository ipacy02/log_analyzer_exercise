import argparse
import os
import json
import csv
from collections import Counter
from datetime import datetime

def parse_log_line(line):

    try:
        data = json.loads(line)
        return {
            "timestamp": data.get("timestamp"),
            "level": data.get("level"),
            "message": data.get("message")
        }
    except json.JSONDecodeError:

        parts = line.split(" ", 3)

        if len(parts) >= 4:
            timestamp = f"{parts[0]} {parts[1]}"
            level = parts[2].strip()
            message = parts[3]
            return {
                "timestamp": timestamp,
                "level": level,
                "message": message
            }

    return None
#check if it is in time range


def is_within_time_range(log_time_str, from_str, to_str):

    time_format = "%Y-%m-%d %H:%M"

    try:
        log_time_truncated = log_time_str[:16]
        log_datetime = datetime.strptime(log_time_truncated, time_format)

        if from_str:
            from_datetime = datetime.strptime(from_str, time_format)
            if log_datetime < from_datetime:
                return False

        if to_str:
            to_datetime = datetime.strptime(to_str, time_format)
            if log_datetime > to_datetime:
                return False

        return True
    except (ValueError, TypeError):
        return True

#this is the main class
def main():

    parser = argparse.ArgumentParser(description="Log Analyze CLI")

    parser.add_argument('--level', choices=['INFO', 'WARNING', 'ERROR'], help="Filter logs by level")
    parser.add_argument('--from', dest='from_time', help="Start time window (YYYY-MM-DD HH:MM)")
    parser.add_argument('--to', dest='to_time', help="End time window (YYYY-MM-DD HH:MM)")

    parser.add_argument('--export', help="Path to export summary CSV file (e.g. summary.csv)")

    args = parser.parse_args()

    if not os.path.exists(args.file):
        print(f"Error: The file '{args.file}' does not exist.")
        return

    total_logs = 0
    counters = {"INFO": 0, "WARNING": 0, "ERROR": 0}
    error_messages = Counter()
    failure_timestamps = []

    with open(args.file, 'r', encoding='utf-8') as file:
        for line in file:
            clean_line = line.strip()
            if not clean_line:
                continue

            parsed_data = parse_log_line(clean_line)
            if not parsed_data:
                continue

            log_level = parsed_data["level"]
            log_time = parsed_data["timestamp"]
            log_msg = parsed_data["message"]

            if args.level and log_level != args.level:
                continue

            if not is_within_time_range(log_time, args.from_time, args.to_time):
                continue

            total_logs += 1


            if log_level in counters:
                counters[log_level] += 1

            if log_level == "ERROR":
                error_messages[log_msg] += 1
                time_only = log_time.split(" ")[1] if " " in log_time else log_time
                failure_timestamps.append(time_only)

    most_common_err = "None"
    if error_messages:
        most_common_err = error_messages.most_common(1)[0][0]


    print(f"Total logs:           {total_logs}")
    print(f"Errors:                 {counters['ERROR']}")
    print(f"Warnings:              {counters['WARNING']}")
    print(f"Info:                  {counters['INFO']}")
    print(f'Most frequent error:  "{most_common_err}"')

    ts_display = ", ".join(failure_timestamps[:5])
    if len(failure_timestamps) > 5:
        ts_display += " ..."
    print(f"Failure timestamps:   {ts_display if failure_timestamps else 'None'}")


    if args.export:
        with open(args.export, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['metric', 'value'])  # Write CSV Headers
            writer.writerow(['total_logs', total_logs])
            writer.writerow(['errors', counters['ERROR']])
            writer.writerow(['warnings', counters['WARNING']])
            writer.writerow(['info', counters['INFO']])
            writer.writerow(['most_common_error', most_common_err])
        print(f"\n[Success] Summary exported successfully to: {args.export}")


if __name__ == "__main__":
    main()