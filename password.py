import hashlib
import json

items = ['a', 'b', 'c']
users = {}

for item in items:
    hash = hashlib.sha256(item.encode()).hexdigest()
    
    users["in450" + item] = {
        "password": hash
    }

with open("password.json", "w") as f:
    json.dump(users, f, indent=4)
