# Lesson C2: lists and dictionaries. A tool result is just a dictionary.
servers = ["MA01", "MA02", "SQL01"]
servers.append("MA03")
print(len(servers), "servers; first is", servers[0])

record = {"server": "MA01", "service": "Indexing", "status": "Stopped", "error": None}
print("Status:", record["status"])
record["checked_at"] = "09:14"

fleet = [
    {"server": "MA01", "status": "Stopped"},
    {"server": "MA02", "status": "Running"},
    {"server": "MA03", "status": "Stopped"},
]
stopped = []
for item in fleet:
    if item["status"] == "Stopped":
        stopped.append(item["server"])
print("Stopped servers:", stopped)
print(record)
